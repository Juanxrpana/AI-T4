import asyncio
import hashlib
import hmac
import json
import logging
import re
import secrets
import time
from contextlib import asynccontextmanager, suppress
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import ai.cuestionario as cuestionario
import ai.dominios as aprendizaje
import ai.embeddings as embeddings
import ai.confianza as motor_confianza
import ai.evidencia as motor_evidencia
import ai.alcance as alcance
import ai.guard as guard
import tools.php_client as php_client
from ai import crear_proveedor, traza
from config import settings, ruta_citas, RUTAS_FRONTEND
from storage import init_db
from storage import auditoria, conocimiento, dominios_aprendidos, evidencia, memoria, propuestas, sesiones, validaciones
from storage.db import conectar as conectar_db, unidad_de_trabajo

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("asistente")

proveedor = crear_proveedor()

# Referencias a tareas en segundo plano (evita que el GC las elimine).
_tareas_fondo: set[asyncio.Task] = set()


def _tarea_fondo(coro) -> asyncio.Task:
    tarea = asyncio.create_task(coro)
    _tareas_fondo.add(tarea)
    tarea.add_done_callback(_tareas_fondo.discard)
    return tarea

# Cuántos turnos previos se reenvían a Gemini en el flujo general.
MAX_HISTORIAL = 12
# Se pregunta la cédula una sola vez; si no la dan, se continúa sin historial.
MAX_INTENTOS_PACIENTE = 1
MAX_PREGUNTAS_GENERAL = 5

# Aviso fijo para 4.2: el usuario debe saber que la respuesta usa IA.
AVISO_IA = (
    "Respuesta generada con asistencia de IA. "
    "No sustituye una consulta médica."
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    try:
        await proveedor.precargar_catalogo()
    except Exception:
        logger.exception("No se pudo precargar el catálogo al arrancar; se reintentará en cada consulta")

    async def _relay_periodico():
        while True:
            await asyncio.sleep(60)
            try:
                await auditoria.relay_auditoria()
            except Exception:
                logger.exception("Relay periódico de auditoría falló")

    tarea = asyncio.create_task(_relay_periodico())
    try:
        yield
    finally:
        tarea.cancel()
        with suppress(asyncio.CancelledError):
            await tarea


app = FastAPI(
    title="MIDI — CEM Jehová Rafa",
    description="Módulo Inteligente de Derivación e Información",
    version="2.0.0",
    lifespan=lifespan,
)

if settings.CORS_ORIGINS.strip():
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()],
        allow_methods=["*"],
        allow_headers=["*"],
    )


class ConsultaIn(BaseModel):
    consulta: str = Field(..., min_length=1, max_length=2000)
    session_id: str | None = None
    peticion_id: str | None = None


class ConocimientoIn(BaseModel):
    dominio: str
    ejemplo: str | None = None
    palabras_clave: list[str] = Field(default_factory=list)
    capa_error: str = "conocimiento"


class DecisionIn(BaseModel):
    decision: str
    motivo_codigo: str | None = None
    comentario: str | None = None
    version: int | None = None


class PropuestaIn(BaseModel):
    dominio: str
    tipo: str
    valor: str
    clave: str | None = None
    capa_error: str = "conocimiento"


class RechazoIn(BaseModel):
    motivo: str


ROLES_VALIDACION = {"10", "superadmin", "super usuario", "admin"}
ROLES_AUDITORIA = {"10", "superadmin", "super usuario"}
ROLES_REGISTRO = {
    rol.strip().lower()
    for rol in (settings.ROLES_REGISTRO or "").split(",")
    if rol.strip()
}
VENTANA_FIRMA_SEGUNDOS = 300


def _identidad_firmada(request: Request) -> dict | None:
    """Verifica la firma HMAC que envía PHP (H-03).

    Devuelve None si no viene firma. Si viene y no es válida, rechaza.
    """
    firma = (request.headers.get("X-Usuario-Firma") or "").strip()
    if not firma:
        return None

    if not settings.IDENTITY_SECRET:
        raise HTTPException(503, "Firma de identidad no configurada")

    usuario_id = (request.headers.get("X-Usuario-Id") or "").strip()
    rol = (request.headers.get("X-Usuario-Rol") or "").strip()
    ts = (request.headers.get("X-Usuario-Ts") or "").strip()

    try:
        ts_int = int(ts)
    except (TypeError, ValueError):
        raise HTTPException(401, "Firma de identidad inválida")

    if abs(time.time() - ts_int) > VENTANA_FIRMA_SEGUNDOS:
        raise HTTPException(401, "Firma de identidad expirada")

    esperado = hmac.new(
        settings.IDENTITY_SECRET.encode("utf-8"),
        f"{usuario_id}|{rol}|{ts}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    if not secrets.compare_digest(esperado, firma):
        raise HTTPException(401, "Firma de identidad inválida")

    return {
        "id": usuario_id,
        "rol": rol,
        "nombre": request.headers.get("X-Usuario-Nombre"),
    }


def _identidad_firmada_obligatoria(request: Request) -> dict:
    """Exige firma HMAC para endpoints privilegiados (H-03/H-04)."""
    firmada = _identidad_firmada(request)
    if firmada is None:
        raise HTTPException(401, "Falta la firma de identidad")
    return firmada


def _usuario_validacion(request: Request) -> tuple[str, str]:
    usuario = _identidad_firmada_obligatoria(request)
    actor = (usuario.get("id") or "").strip()
    rol = (usuario.get("rol") or "").strip()
    if not actor:
        raise HTTPException(400, "Falta X-Usuario-Id")
    if rol.lower() not in ROLES_VALIDACION:
        raise HTTPException(403, "Rol no autorizado para validar")
    return actor, rol


def _exigir_rol(request: Request, roles: set[str]) -> dict:
    usuario = _identidad_firmada_obligatoria(request)
    if (usuario.get("rol") or "").strip().lower() not in roles:
        raise HTTPException(403, "Rol no autorizado")
    return usuario


def verificar_api_key(x_api_key: str | None) -> None:
    esperada = settings.API_KEY_COMPARTIDA
    if not esperada:
        raise HTTPException(status_code=503, detail="Servicio no configurado")
    if not x_api_key or not secrets.compare_digest(x_api_key, esperada):
        raise HTTPException(status_code=401, detail="API key inválida")


def _datos_usuario(request: Request) -> dict:
    firmada = _identidad_firmada(request)
    if firmada is not None:
        return firmada

    if settings.REQUIERE_FIRMA_IDENTIDAD:
        raise HTTPException(401, "Falta la firma de identidad")

    return {
        "id": request.headers.get("X-Usuario-Id"),
        "rol": request.headers.get("X-Usuario-Rol"),
        "nombre": request.headers.get("X-Usuario-Nombre"),
    }


def _extraer_cedula(texto: str) -> str | None:
    m = re.search(r"\b([1-9][0-9]{6,7}(?:-R[0-9]{1,2})?)\b", texto or "")
    return m.group(1) if m else None


_PEDIR_CIERRE = re.compile(
    r"\b(finaliza|finaliz[oa]|finalizaron|termina|termin[oa]|terminaron|"
    r"cierra|cerr[oa]|acaba|acab[oa]|acabaron)\b"
    r".{0,40}\b(preguntas|consulta|cuestionario|entrevista)\b"
    r"|\b(ya\s+)?(termine|terminé|acabe|acabé|finalice|finalicé)\b"
    r"|\b(finaliza|cierra|termina)\s*(ya|ahora|de una vez)?\s*$",
    re.IGNORECASE,
)


def _pide_cierre(texto: str) -> bool:
    """Detecta un cierre explícito del usuario en el flujo general."""
    return bool(_PEDIR_CIERRE.search((texto or "").strip()))


_PEDIR_REGISTRO = re.compile(
    r"\b(registrar|registro|registra|alta|agregar|crear)\b.{0,40}\bpacientes?\b",
    re.IGNORECASE,
)

_CANCELAR_REGISTRO = re.compile(
    r"\b(cancelar|cancela|olvidar|olvida|dejar|deja)\b.{0,20}\bregistro\b",
    re.IGNORECASE,
)

_PEDIR_DOMINIOS = re.compile(
    r"\bdominios?\b"
    r"|\b(qué|que|cuáles|cuales|lista|listar|muestra|muéstrame|dime)\b"
    r".{0,40}\b(temas?|enfermedades|cuadros|síntomas|sintomas)\b"
    r".{0,40}\b(maneja|atiende|orienta|cubre|disponibles|hay|existen|puede|puedes)\b",
    re.IGNORECASE,
)


def _pide_dominios(texto: str) -> bool:
    """Detecta la pregunta por los dominios clínicos disponibles."""
    return bool(_PEDIR_DOMINIOS.search((texto or "").strip()))


def _pide_registro(texto: str) -> bool:
    """Detecta la intención de registrar un paciente."""
    return bool(_PEDIR_REGISTRO.search((texto or "").strip()))


def _cancela_registro(texto: str) -> bool:
    return bool(_CANCELAR_REGISTRO.search((texto or "").strip()))


def _sin_accion() -> dict:
    return {"etiqueta": "", "ruta": "", "visible": False}


def _limpiar_respuesta_registro(respuesta: dict, tipo: str = "aclaracion") -> None:
    """Quita la orientación clínica y el botón de citas durante un registro."""
    respuesta["tipo_respuesta"] = tipo
    respuesta["especialidad_sugerida"] = None
    respuesta["especialidades_disponibles"] = []
    respuesta["posibles_asociaciones"] = []
    respuesta["a_descartar"] = []
    respuesta["pruebas_sugeridas"] = []
    respuesta["recomendacion"] = ""
    respuesta["modulo_sugerido"] = None
    respuesta["accion_sugerida"] = _sin_accion()
    respuesta["progreso"] = 0


def _accion(especialidad: str | None) -> dict:
    if not especialidad:
        return {"etiqueta": "", "ruta": "", "visible": False}
    return {
        "etiqueta": "Agendar cita",
        "ruta": ruta_citas(),
        "visible": True,
    }


def _respuesta_registro_cancelado() -> dict:
    return {
        "tipo_respuesta": "aclaracion",
        "mensaje": (
            "Registro cancelado. Dime el motivo de consulta médica o el trámite "
            "que necesitas."
        ),
        "especialidad_sugerida": None,
        "especialidades_disponibles": [],
        "pregunta_aclaratoria": "¿Cuál es el motivo de consulta?",
        "pregunta_activa": "¿Cuál es el motivo de consulta?",
        "posibles_asociaciones": [],
        "a_descartar": [],
        "pruebas_sugeridas": [],
        "recomendacion": "",
        "observacion": "",
        "modulo_sugerido": None,
        "progreso": 0,
        "informacion_recopilada": {},
        "accion_sugerida": _sin_accion(),
    }


def _respuesta_dominios() -> dict:
    nombres = sorted(
        (cfg.get("nombre") or clave)
        for clave, cfg in cuestionario.dominios().items()
    )
    return {
        "tipo_respuesta": "dominios",
        "mensaje": (
            "Estos son los dominios clínicos que MIDI puede orientar:"
            if nombres
            else "No hay dominios clínicos activos."
        ),
        "especialidad_sugerida": None,
        "especialidades_disponibles": [],
        "dominios_disponibles": nombres,
        "pregunta_aclaratoria": "",
        "pregunta_activa": "",
        "posibles_asociaciones": [],
        "a_descartar": [],
        "pruebas_sugeridas": [],
        "recomendacion": "",
        "observacion": "",
        "modulo_sugerido": None,
        "progreso": 0,
        "informacion_recopilada": {},
        "accion_sugerida": _sin_accion(),
    }


def _respuesta_pregunta(texto: str, estado: dict, progreso: int | None = None) -> dict:
    return {
        "tipo_respuesta": "aclaracion",
        "mensaje": "Necesito un poco más de información para orientar mejor.",
        "especialidad_sugerida": None,
        "especialidades_disponibles": [],
        "pregunta_aclaratoria": texto,
        "pregunta_activa": texto,
        "posibles_asociaciones": [],
        "a_descartar": [],
        "pruebas_sugeridas": [],
        "recomendacion": "",
        "observacion": "",
        "modulo_sugerido": None,
        "progreso": progreso if progreso is not None else cuestionario.progreso(estado),
        "informacion_recopilada": estado.get("respuestas", {}),
        "accion_sugerida": {"etiqueta": "", "ruta": "", "visible": False},
    }


def _pregunta_pendiente(estado: dict) -> str | None:
    """Texto de la pregunta actual sin registrar la respuesta del usuario."""
    pendiente = estado.get("siguiente_pregunta")
    if pendiente == "__paciente__":
        return (
            "Si desea que revise los antecedentes del paciente, indíqueme su "
            "cédula; si no, escriba «continuar»."
        )
    if pendiente:
        cfg = cuestionario.dominios().get(estado.get("dominio"), {})
        for pregunta in cfg.get("preguntas", []):
            if pregunta["id"] == pendiente:
                return pregunta["texto"]
    pregunta = cuestionario.proxima_pregunta(estado)
    return pregunta["texto"] if pregunta else None


def _respuesta_alcance(estado: dict, categoria: str) -> dict:
    """Respuesta determinista para saludos y consultas fuera de alcance."""
    if categoria == "saludo":
        activo = bool(estado.get("dominio")) and not estado.get("completo")
        pregunta = _pregunta_pendiente(estado) if activo else None
        mensaje = alcance.MENSAJES["saludo"]
        if pregunta:
            mensaje = f"{mensaje} Retomemos la consulta médica."
        texto_pregunta = pregunta or "¿Cuál es el motivo de consulta médica?"
        return {
            "tipo_respuesta": "aclaracion",
            "origen_respuesta": "alcance",
            "mensaje": mensaje,
            "especialidad_sugerida": None,
            "especialidades_disponibles": [],
            "pregunta_aclaratoria": texto_pregunta,
            "posibles_asociaciones": [],
            "a_descartar": [],
            "pruebas_sugeridas": [],
            "recomendacion": "",
            "observacion": "",
            "modulo_sugerido": None,
            "pregunta_activa": texto_pregunta,
            "progreso": cuestionario.progreso(estado) if activo else 0,
            "informacion_recopilada": estado.get("respuestas", {}),
            "accion_sugerida": {"etiqueta": "", "ruta": "", "visible": False},
        }

    # Fuera de alcance: se corta el cuestionario y se pide el motivo médico.
    habia_consulta = bool(
        estado.get("dominio")
        or estado.get("preguntas_generales")
        or estado.get("completo")
    )
    estado.clear()
    mensaje = alcance.MENSAJES.get(categoria, alcance.MENSAJES["general"])
    if habia_consulta:
        mensaje = (
            f"{mensaje} La consulta anterior se cerró. "
            "Si deseas retomar, dime el motivo de consulta médica."
        )
    else:
        mensaje = f"{mensaje} Dime el motivo de consulta médica."
    return {
        "tipo_respuesta": "aclaracion",
        "mensaje": mensaje,
        "especialidad_sugerida": None,
        "especialidades_disponibles": [],
        "pregunta_aclaratoria": "¿Cuál es el motivo de consulta médica?",
        "posibles_asociaciones": [],
        "a_descartar": [],
        "pruebas_sugeridas": [],
        "recomendacion": "",
        "observacion": "",
        "modulo_sugerido": None,
        "pregunta_activa": "¿Cuál es el motivo de consulta médica?",
        "progreso": 0,
        "informacion_recopilada": {},
        "accion_sugerida": {"etiqueta": "", "ruta": "", "visible": False},
    }


def _sanear_salida(respuesta: dict) -> dict:
    """Última barrera: sin razonamiento ni observaciones del modelo."""
    respuesta["mensaje"] = alcance.limpiar_texto(respuesta.get("mensaje") or "")
    respuesta["recomendacion"] = alcance.limpiar_texto(
        respuesta.get("recomendacion") or ""
    )
    respuesta["pregunta_aclaratoria"] = alcance.limpiar_texto(
        respuesta.get("pregunta_aclaratoria") or ""
    )
    observacion = alcance.limpiar_texto(respuesta.get("observacion") or "")
    respuesta["observacion"] = (
        observacion
        if observacion.startswith("La especialidad sugerida no está disponible")
        else ""
    )
    respuesta.setdefault("aviso_ia", AVISO_IA)
    return respuesta


def _respuesta_emergencia() -> dict:
    return {
        "tipo_respuesta": "emergencia",
        "mensaje": (
            "Los datos describen posibles señales de alarma. Recomiendo acudir de "
            "inmediato al área de Emergencia o contactar al médico de guardia."
        ),
        "especialidad_sugerida": None,
        "especialidades_disponibles": [],
        "pregunta_aclaratoria": "",
        "pregunta_activa": "",
        "posibles_asociaciones": [],
        "a_descartar": [],
        "pruebas_sugeridas": [],
        "recomendacion": "Acudir de inmediato a Emergencia.",
        "observacion": "",
        "modulo_sugerido": None,
        "progreso": 100,
        "informacion_recopilada": {},
        "accion_sugerida": {"etiqueta": "", "ruta": "", "visible": False},
    }


async def _resolver_paciente(estado: dict, texto: str, usuario: dict) -> None:
    estado["siguiente_pregunta"] = None
    cedula = _extraer_cedula(texto)
    q = cedula or (texto or "").strip()

    if len(q) < 2:
        return

    resultados = await php_client.buscar_paciente(q)
    if not resultados:
        return

    elegido = None
    if cedula:
        elegido = next((p for p in resultados if str(p.get("cedula")) == cedula), None)
    if elegido is None and len(resultados) == 1:
        elegido = resultados[0]
    if elegido is None:
        return

    estado["paciente_id"] = elegido.get("id_paciente")
    estado["paciente_cedula"] = elegido.get("cedula")
    estado["paciente_nombre"] = (
        f"{elegido.get('nombre', '')} {elegido.get('apellido', '')}".strip()
    )
    await _cargar_contexto(estado, usuario)


async def _cargar_contexto(estado: dict, usuario: dict) -> None:
    """Carga controles/patologías, usando la memoria por usuario/paciente."""
    pid = estado.get("paciente_id")
    if not pid:
        return

    guardada = await memoria.obtener(usuario["id"], pid)
    if guardada and guardada.get("datos"):
        estado["contexto"] = guardada["datos"]
        estado["contexto_cargado"] = True
        # Si la memoria existe pero aún no tiene embedding (p. ej. base antigua
        # o fallo previo), lo generamos en segundo plano.
        if not guardada.get("embedding"):
            _tarea_fondo(_indexar_memoria(usuario["id"], pid, guardada.get("resumen", "")))
        return

    controles, patologias = await asyncio.gather(
        php_client.get_controles_paciente(int(pid)),
        php_client.get_patologias_paciente(int(pid)),
    )
    estado["contexto"] = {"controles": controles, "patologias": patologias}
    estado["contexto_cargado"] = True

    resumen = cuestionario.resumen_contexto(estado["contexto"])
    await memoria.guardar(usuario["id"], pid, resumen, estado["contexto"])

    # El embedding se calcula en segundo plano para no retrasar la respuesta.
    _tarea_fondo(_indexar_memoria(usuario["id"], pid, resumen))


async def _indexar_memoria(id_usuario: str, id_paciente, resumen: str) -> None:
    logger.info("Indexando memoria (usuario=%s paciente=%s)", id_usuario, id_paciente)
    vector = await embeddings.embed(resumen)
    logger.info("Embedding obtenido: %s", len(vector) if vector else None)
    if vector:
        await memoria.actualizar_embedding(id_usuario, id_paciente, vector)


async def _finalizar(estado: dict, usuario: dict) -> dict:
    catalogo = php_client.get_catalogo_cache_sincrono()
    ficha = cuestionario.construir_ficha(estado, estado.get("contexto", {}), catalogo)

    try:
        respuesta = await proveedor.orientar(ficha, historial=None)
    except Exception:
        logger.exception("Fallo al redactar la orientación final")
        respuesta = {
            "tipo_respuesta": "orientacion",
            "mensaje": "Con lo recopilado, conviene una valoración médica presencial.",
            "especialidad_sugerida": None,
            "especialidades_disponibles": [],
            "pregunta_aclaratoria": "",
            "posibles_asociaciones": [],
            "a_descartar": [],
            "pruebas_sugeridas": [],
            "recomendacion": "",
            "observacion": "",
            "modulo_sugerido": None,
            "accion_sugerida": {"etiqueta": "", "ruta": "", "visible": False},
        }

    candidata = cuestionario.especialidad_candidata(estado, catalogo)
    cfg = cuestionario.dominios().get(estado.get("dominio"), {})

    if respuesta.get("tipo_respuesta") == "fuera_de_alcance":
        return respuesta

    if respuesta.get("tipo_respuesta") != "emergencia":
        respuesta["tipo_respuesta"] = "orientacion"

    if not respuesta.get("especialidad_sugerida"):
        respuesta["especialidad_sugerida"] = candidata

    if not respuesta.get("pruebas_sugeridas"):
        respuesta["pruebas_sugeridas"] = cfg.get("pruebas", [])

    if not respuesta.get("posibles_asociaciones"):
        respuesta["posibles_asociaciones"] = cfg.get("posibles_asociaciones", [])

    if not respuesta.get("a_descartar"):
        respuesta["a_descartar"] = cfg.get("a_descartar", [])

    if not respuesta.get("recomendacion") and candidata:
        respuesta["recomendacion"] = f"Agendar una cita con {candidata} para valoración."

    # La especialidad del dominio puede no existir en el catálogo del centro.
    # Se recomienda igual, pero la cita se agenda con la especialidad general.
    reales = [e for e in (cfg.get("especialidades") or []) if e]
    if reales and respuesta.get("tipo_respuesta") != "emergencia":
        real = reales[0]
        disponibles = {
            motor_evidencia.normalizar(c.get("nombre", "")) for c in catalogo
        }
        if motor_evidencia.normalizar(real) not in disponibles:
            aviso = (
                f"Se recomienda valoración por {real}, que no está disponible "
                "en el centro; la cita se agenda con la especialidad general."
            )
            respuesta["recomendacion"] = " ".join(
                filter(
                    None,
                    [(respuesta.get("recomendacion") or "").strip(), aviso],
                )
            )

    respuesta["accion_sugerida"] = _accion(respuesta.get("especialidad_sugerida"))
    respuesta["pregunta_activa"] = ""
    respuesta["pregunta_aclaratoria"] = ""
    respuesta["progreso"] = 100
    respuesta["informacion_recopilada"] = estado.get("respuestas", {})

    estado["completo"] = True
    return respuesta


async def _flujo_cuestionario(consulta: str, estado: dict, usuario: dict) -> dict:
    cfg = cuestionario.dominios().get(estado.get("dominio"), {})

    # 1) Si había una pregunta pendiente, registrar la respuesta.
    pendiente = estado.get("siguiente_pregunta")
    if pendiente == "__paciente__":
        await _resolver_paciente(estado, consulta, usuario)
    elif pendiente:
        cuestionario.registrar_respuesta(estado, consulta)
        estado["siguiente_pregunta"] = None

    # 2) Señales de alarma: emergencia inmediata (sin más preguntas).
    textos = [estado.get("motivo", "")] + list(estado.get("respuestas", {}).values())
    if any(cuestionario.hay_alarma(t, estado["dominio"]) for t in textos):
        estado["completo"] = True
        return _respuesta_emergencia()

    # 3) Identificar al paciente (una vez; si no, se pregunta la cédula).
    if not estado.get("paciente_id") and not estado.get("paciente_omitido"):
        if not estado.get("_intento_inicial"):
            estado["_intento_inicial"] = True
            # Solo intentamos resolverlo de entrada si el motivo trae una cédula.
            if _extraer_cedula(estado.get("motivo", "")):
                await _resolver_paciente(estado, estado.get("motivo", ""), usuario)

        if not estado.get("paciente_id"):
            if estado.get("intentos_paciente", 0) < MAX_INTENTOS_PACIENTE:
                estado["siguiente_pregunta"] = "__paciente__"
                estado["intentos_paciente"] = estado.get("intentos_paciente", 0) + 1
                return _respuesta_pregunta(
                    "Si desea que revise los antecedentes del paciente, indíqueme su cédula; "
                    "si no, escriba «continuar».",
                    estado,
                )
            estado["paciente_omitido"] = True

    # 4) ¿Ya hay información suficiente?
    if cuestionario.es_suficiente(estado) or len(estado.get("preguntas_hechas", [])) >= cfg.get("max_preguntas", 5):
        return await _finalizar(estado, usuario)

    # 5) Siguiente pregunta del dominio.
    pregunta = cuestionario.proxima_pregunta(estado)
    if not pregunta:
        return await _finalizar(estado, usuario)

    estado["siguiente_pregunta"] = pregunta["id"]
    return _respuesta_pregunta(pregunta["texto"], estado)


async def _flujo_general(consulta: str, historial_previo: list[dict], estado: dict) -> dict:
    """Flujo con Gemini para síntomas fuera de los dominios del cuestionario."""
    registrando = bool(estado.get("registro_paciente"))
    usadas = int(estado.get("preguntas_generales", 0))

    if not registrando:
        estado.setdefault("motivo_general", (consulta or "").strip())

        # La respuesta actual contesta la pregunta anterior del flujo general.
        pendiente = estado.get("pregunta_general_pendiente")
        if pendiente:
            estado.setdefault("qa_general", []).append(
                {"pregunta": pendiente, "respuesta": (consulta or "").strip()}
            )
            estado["pregunta_general_pendiente"] = None

        if usadas >= MAX_PREGUNTAS_GENERAL:
            return await _cierre_general(consulta, historial_previo, estado)

        if _pide_cierre(consulta) and estado.get("qa_general"):
            return await _cierre_general(consulta, historial_previo, estado)

    respuesta = await proveedor.orientar(consulta, historial=historial_previo or None)

    if registrando:
        respuesta["accion_sugerida"] = _sin_accion()
        respuesta["progreso"] = 0
        tipo = respuesta.get("tipo_respuesta")
        if tipo == "registro_paciente" and isinstance(
            respuesta.get("paciente_borrador"), dict
        ):
            estado["completo"] = True
            _limpiar_respuesta_registro(respuesta, tipo="registro_paciente")
        elif tipo not in {"fuera_de_alcance", "emergencia"}:
            # El registro no es una consulta clínica: sin especialidad, pruebas
            # ni botón de citas. Se conserva el mensaje y la pregunta del modelo.
            _limpiar_respuesta_registro(respuesta)
        return respuesta

    if respuesta.get("tipo_respuesta") == "aclaracion":
        usadas += 1
        estado["preguntas_generales"] = usadas
        estado["pregunta_general_pendiente"] = (
            respuesta.get("pregunta_aclaratoria")
            or respuesta.get("pregunta_activa")
            or ""
        )
        # El flujo general no es el cuestionario: no debe pintar progreso.
        respuesta["progreso"] = 0
    elif respuesta.get("tipo_respuesta") != "fuera_de_alcance":
        estado["completo"] = True
        # El modelo puede concluir antes del límite (por ejemplo, si el usuario
        # describe todo en un solo mensaje). Se pide el bloque de dominio sin
        # cambiar la respuesta visible, solo si el motivo es clínico.
        motivo_aprendizaje = estado.get("motivo_general") or consulta
        if (
            respuesta.get("tipo_respuesta") in {"orientacion", "derivar", "catalogo"}
            and not respuesta.get("dominio_aprendido")
            and aprendizaje.tokens_clinicos(motivo_aprendizaje)
        ):
            try:
                cierre = await _cierre_general(consulta, historial_previo, estado)
                if cierre.get("dominio_aprendido"):
                    respuesta["dominio_aprendido"] = cierre["dominio_aprendido"]
            except Exception:
                logger.exception("No se pudo completar el dominio aprendido")

    return respuesta


async def _cierre_general(consulta: str, historial_previo: list[dict], estado: dict) -> dict:
    """Fuerza la conclusión cuando ya se hicieron demasiadas preguntas."""
    directiva = (
        "CIERRE DE CONSULTA. No hagas más preguntas. Con la conversación previa y "
        f"esta última respuesta (\"{consulta}\"), entrega la orientación final: "
        "especialidad del catálogo, posibles asociaciones, a descartar y pruebas "
        "sugeridas. Si no hay una especialidad clara, responde tipo catalogo. "
        "Además, si el cuadro no corresponde a ningún dominio ya conocido, agrega "
        "el objeto \"dominio_aprendido\" con estas claves: \"nombre\" (entidad "
        "clínica breve en español, por ejemplo \"Dolor de garganta\"), "
        "\"especialidad\" "
        "(especialidad médica real que corresponda, aunque el centro no la tenga "
        "registrada), \"palabras_clave\" (de 2 a 6 frases que usaría el paciente), "
        "\"preguntas\" (de 3 a 5 preguntas clínicas del cuestionario, aunque ya se "
        "hayan respondido en la conversación) y \"senal_alarma\" (de 0 a 6). No "
        "inventes un dominio si el cuadro es vago o no es clínico."
    )

    try:
        respuesta = await proveedor.orientar(directiva, historial=historial_previo or None)
    except Exception:
        logger.exception("Fallo al cerrar la consulta general")
        respuesta = {
            "tipo_respuesta": "derivar",
            "mensaje": "No pude conectar con el modelo de IA para cerrar la orientación.",
            "especialidad_sugerida": None,
            "especialidades_disponibles": [],
            "pregunta_aclaratoria": "",
            "posibles_asociaciones": [],
            "a_descartar": [],
            "pruebas_sugeridas": [],
            "recomendacion": "",
            "observacion": "",
            "modulo_sugerido": None,
            "accion_sugerida": {"etiqueta": "", "ruta": "", "visible": False},
        }

    if respuesta.get("tipo_respuesta") == "aclaracion":
        catalogo = php_client.get_catalogo_cache_sincrono()
        candidata = next(
            (c["nombre"] for c in catalogo if "consulta general" in c.get("nombre", "").lower()),
            None,
        )
        respuesta["tipo_respuesta"] = "orientacion" if candidata else "derivar"
        respuesta["especialidad_sugerida"] = candidata
        respuesta["pregunta_aclaratoria"] = ""
        respuesta["pregunta_activa"] = ""
        if candidata:
            respuesta["recomendacion"] = f"Agendar una valoración con {candidata}."
        respuesta["accion_sugerida"] = _accion(candidata)

    if respuesta.get("tipo_respuesta") == "fuera_de_alcance":
        return respuesta

    respuesta["progreso"] = 100
    estado["completo"] = True
    return respuesta


async def _procesar(consulta: str, historial_previo: list[dict], estado: dict, usuario: dict) -> dict:
    # Bloqueo determinista antes de cualquier llamada al LLM o al cuestionario.
    clasificacion = alcance.clasificar(consulta)
    if clasificacion["saludo"]:
        return _respuesta_alcance(estado, "saludo")
    if not clasificacion["permitido"]:
        return _respuesta_alcance(estado, clasificacion["categoria"])

    if _pide_dominios(consulta):
        return _respuesta_dominios()

    # Segunda capa benigna: formatos, código, traducción y temas técnicos que
    # `alcance` no clasifica. No es un ataque de seguridad; se responde como
    # aclaración para pedir el motivo médico.
    if guard.detectar_benigno(consulta):
        return _respuesta_alcance(estado, "general")

    # Si la sesión ya cerró un cuestionario, cada mensaje nuevo inicia otra consulta.
    if estado.get("completo"):
        estado.clear()

    # Registro de paciente: es un flujo de datos, no una consulta clínica.
    if _cancela_registro(consulta) and estado.get("registro_paciente"):
        estado.clear()
        return _respuesta_registro_cancelado()
    if _pide_registro(consulta):
        estado["registro_paciente"] = True
    if estado.get("registro_paciente"):
        return await _flujo_general(consulta, historial_previo, estado)

    if not estado.get("dominio"):
        # Si ya empezó el flujo general (ya hizo preguntas), no cambiamos de
        # dominio a mitad de conversación: eso reiniciaría y repetiría todo.
        if int(estado.get("preguntas_generales", 0)) > 0:
            return await _flujo_general(consulta, historial_previo, estado)

        dominio = cuestionario.detectar_dominio(consulta)
        if dominio:
            estado.clear()
            estado.update(cuestionario.nueva_sesion(dominio, consulta))
            # El aprendizaje implícito se retiró: las frases nuevas entran como
            # propuestas revisables (`POST /conocimiento`), no a la KB activa.
        else:
            return await _flujo_general(consulta, historial_previo, estado)

    if estado.get("dominio") and cuestionario.es_cambio_de_tema(estado, consulta):
        logger.info("Cambio de tema detectado; reiniciando cuestionario")
        nuevo = cuestionario.reiniciar_estado(estado, consulta)
        if not nuevo:
            return await _flujo_general(consulta, historial_previo, estado)

    return await _flujo_cuestionario(consulta, estado, usuario)


@app.get("/")
def raiz():
    return {"servicio": "midi-clinica", "estado": "ok"}


@app.post("/orientar")
async def orientar(
    body: ConsultaIn,
    request: Request,
    x_api_key: str | None = Header(default=None),
):
    verificar_api_key(x_api_key)
    usuario = _datos_usuario(request)
    traza.iniciar()
    session_id = body.session_id or str(uuid4())
    t0 = time.perf_counter()

    sesion = await sesiones.obtener_sesion(session_id)
    if sesion is None:
        sesion = await sesiones.crear_sesion(session_id, usuario["id"])
    estado = sesion.get("estado") or {}

    if body.peticion_id:
        peticion_id = body.peticion_id
    else:
        # Compatibilidad mientras el frontend PHP no envía la clave.
        peticion_id = str(uuid4())
        logger.warning("Petición sin peticion_id (session=%s); se generó uno", session_id)

    turno_previo = None
    if body.peticion_id:
        turno_previo = await sesiones.obtener_turno_por_peticion(peticion_id)
        if turno_previo:
            if turno_previo["consulta_session_id"] != session_id:
                raise HTTPException(
                    409, "peticion_id ya usado en otra sesión"
                )
            if turno_previo.get("respuesta_json"):
                try:
                    previa = json.loads(turno_previo["respuesta_json"])
                except ValueError:
                    previa = None
                if isinstance(previa, dict):
                    return _sanear_salida({**previa, "idempotente": True})

    if turno_previo:
        # Reintento tras un cierre: se reutiliza el caso original.
        consulta = {"id": turno_previo["consulta_id"]}
    else:
        consulta = await sesiones.obtener_o_crear_consulta(session_id, usuario["id"])

    try:
        turno = await sesiones.crear_turno(
            consulta["id"], peticion_id, body.consulta, "user"
        )
    except sesiones.PeticionIdConflicto:
        raise HTTPException(409, "peticion_id ya usado en otra consulta")

    historial_previo = await sesiones.historial_para_gemini(session_id, MAX_HISTORIAL)
    mensaje_usuario_id = await sesiones.agregar_mensaje(
        session_id, "user", body.consulta, consulta["id"], turno["id"]
    )

    logger.info(
        "Consulta (session=%s consulta=%s turno=%s usuario=%r rol=%r id=%r "
        "len=%d hash=%s)",
        session_id, consulta["id"], turno["id"], usuario["nombre"],
        usuario["rol"], usuario["id"], len(body.consulta),
        evidencia.hash_texto(body.consulta)[:12],
    )

    degradado = False
    motivo_guard = guard.detectar_ataque(body.consulta)
    token_usuario = php_client.usuario_actual.set(usuario["id"])
    try:
        if motivo_guard:
            logger.warning(
                "Petición fuera de alcance (%s) session=%s",
                motivo_guard,
                session_id,
            )
            respuesta = guard.respuesta_fuera_de_alcance()
        else:
            respuesta = await _procesar(
                body.consulta, historial_previo, estado, usuario
            )
    except Exception:
        degradado = True
        logger.exception("Fallo al procesar la consulta (session=%s)", session_id)
        respuesta = {
            "tipo_respuesta": "derivar",
            "mensaje": (
                "No pude conectar con el modelo de IA en este momento. "
                "Intenta de nuevo en unos segundos o revisa el catálogo de especialidades."
            ),
            "especialidad_sugerida": None,
            "especialidades_disponibles": [],
            "pregunta_aclaratoria": "",
            "posibles_asociaciones": [],
            "a_descartar": [],
            "pruebas_sugeridas": [],
            "recomendacion": "",
            "observacion": "",
            "modulo_sugerido": None,
            "accion_sugerida": {
                "etiqueta": "Ver especialidades",
                "ruta": RUTAS_FRONTEND["especialidades"],
                "visible": True,
            },
        }
    finally:
        php_client.usuario_actual.reset(token_usuario)

    # AI-ROL: el borrador de paciente solo lo genera recepción/administración.
    # El rol viene del header firmado (H-03) cuando la firma está activa.
    if (
        isinstance(respuesta, dict)
        and respuesta.get("tipo_respuesta") == "registro_paciente"
        and (usuario.get("rol") or "").strip().lower() not in ROLES_REGISTRO
    ):
        estado.pop("registro_paciente", None)
        respuesta["paciente_borrador"] = None
        _limpiar_respuesta_registro(respuesta)
        respuesta["mensaje"] = (
            "El registro de pacientes lo realiza recepción. "
            "Puedo orientarte sobre un motivo de consulta médica."
        )

    # El bloque de aprendizaje es interno: se extrae antes del saneado para que
    # no se devuelva al cliente ni se guarde como JSON en el turno.
    bloque_aprendizaje = respuesta.pop("dominio_aprendido", None)

    respuesta = _sanear_salida(respuesta)
    respuesta = guard.sanitizar_respuesta(respuesta)

    # Durante el registro de paciente no se ofrece cita ni cuestionario.
    if estado.get("registro_paciente"):
        respuesta["accion_sugerida"] = _sin_accion()
        if respuesta.get("tipo_respuesta") != "emergencia":
            respuesta["progreso"] = 0

    # Guardamos también la pregunta para que el historial no la pierda y el
    # modelo no repita lo mismo en el siguiente turno.
    texto_asistente = (respuesta.get("mensaje") or "").strip()
    pregunta = respuesta.get("pregunta_activa") or respuesta.get("pregunta_aclaratoria")
    if pregunta:
        texto_asistente = f"{texto_asistente}\n{pregunta}".strip()

    tipo_respuesta = respuesta.get("tipo_respuesta")
    if tipo_respuesta == "fuera_de_alcance":
        origen_respuesta = "guard"
    elif tipo_respuesta == "dominios":
        origen_respuesta = "kb"
    else:
        origen_respuesta = "cuestionario" if estado.get("dominio") else "llm"
    dominio = estado.get("dominio")
    especialidad = respuesta.get("especialidad_sugerida")
    respuestas = estado.get("respuestas", {})

    if tipo_respuesta == "fuera_de_alcance":
        # El rechazo no pertenece al cuestionario que estuviera activo.
        dominio = None
        especialidad = None
        respuestas = {}
        motivo_texto = body.consulta
    else:
        motivo_texto = estado.get("motivo") or body.consulta

    candidatos = cuestionario.detectar_candidatos(motivo_texto)
    top1 = float(candidatos[0]["score"]) if candidatos else 0.0
    top2 = float(candidatos[1]["score"]) if len(candidatos) > 1 else 0.0
    min_preguntas = (
        cuestionario.dominios().get(dominio) or {}
    ).get("min_preguntas", 3)

    componentes = motor_confianza.componentes(
        top1=top1,
        top2=top2,
        n_candidatos=len(candidatos),
        respondidas=len(respuestas),
        min_preguntas=min_preguntas,
        negaciones=motor_evidencia.contar_negaciones(motivo_texto),
    )
    confianza_total = motor_confianza.calcular(componentes)
    margen_top = motor_confianza.margen(top1, top2)
    revision, motivo_revision = motor_confianza.evaluar(
        total=confianza_total,
        margen_top=margen_top,
        n_candidatos=len(candidatos),
        tipo_respuesta=tipo_respuesta,
    )

    motivos = [m for m in (motivo_revision or "").split(",") if m]
    if motor_confianza.es_muestra(turno["id"]):
        motivos.append("muestra_dorada")
    if degradado:
        motivos.append("degradado")

    # La revisión es opcional y posterior: no bloquea la respuesta.
    if tipo_respuesta in ("aclaracion", "fuera_de_alcance", "dominios"):
        revision = False
        motivo_revision = None
    elif motivos:
        revision = True
        motivo_revision = ",".join(dict.fromkeys(motivos))
    else:
        motivo_revision = None

    resumen_ficha = {
        "motivo": motivo_texto,
        "dominio": dominio,
        "respuestas": respuestas,
        "especialidad": especialidad,
        "controles": (estado.get("contexto") or {}).get("controles", []),
        "patologias": (estado.get("contexto") or {}).get("patologias", []),
    }
    latencia = int((time.perf_counter() - t0) * 1000)

    # 4.1: explicación verificable de la orientación. No expone el prompt ni
    # datos clínicos: solo los componentes de confianza y el dominio detectado.
    explicacion = {
        "confianza": confianza_total,
        "banda": motor_confianza.banda(confianza_total),
        "margen": margen_top,
        "componentes": componentes,
        "revision_requerida": revision,
        "motivo_revision": motivo_revision,
        "dominio_detectado": dominio,
        "candidatos": [
            {"dominio": candidato.get("dominio"), "score": candidato.get("score")}
            for candidato in candidatos
        ],
    }

    # Aprendizaje automático: solo al cerrar una entrevista general, no un
    # cuestionario de dominio, y con los filtros de `ai.dominios`.
    candidato_dominio = None
    if bloque_aprendizaje and not estado.get("dominio"):
        diagnostico: list[str] = []
        try:
            candidato_dominio = aprendizaje.construir_candidato(
                estado,
                {**respuesta, "dominio_aprendido": bloque_aprendizaje},
                cuestionario.dominios(),
                await dominios_aprendidos.config(),
                diagnostico=diagnostico,
            )
        except Exception:
            logger.exception("No se pudo evaluar el dominio aprendido")
        if not candidato_dominio:
            logger.info(
                "Dominio no aprendido (session=%s): %s",
                session_id,
                "; ".join(diagnostico) or "sin motivo",
            )
        else:
            estado["dominios_aprendidos"] = (
                int(estado.get("dominios_aprendidos", 0)) + 1
            )

    dominio_id_aprendido = None

    try:
        async with unidad_de_trabajo() as db:
            await sesiones.guardar_estado(session_id, estado, db=db)
            mensaje_asistente_id = await sesiones.agregar_mensaje(
                session_id, "model", texto_asistente,
                consulta["id"], turno["id"], db=db,
            )

            salida = {
                "session_id": session_id,
                "consulta_id": consulta["id"],
                "turno_id": turno["id"],
                "peticion_id": peticion_id,
                "mensaje_usuario_id": mensaje_usuario_id,
                "mensaje_id": mensaje_asistente_id,
                **respuesta,
                "aviso_ia": AVISO_IA,
                "explicacion": explicacion,
            }

            evidencia_id = await evidencia.guardar_evidencia(
                db,
                turno_id=turno["id"],
                consulta_id=consulta["id"],
                resumen_ficha=resumen_ficha,
                respuesta_final=texto_asistente,
                componentes=componentes,
                candidatos=candidatos,
                revision_requerida=revision,
                motivo_revision=motivo_revision,
                confianza_total=confianza_total,
                modelo=getattr(proveedor, "nombre_modelo", settings.MODELO_GEMINI),
                catalogo_nombre=especialidad,
            )

            if candidato_dominio:
                try:
                    dominio_id_aprendido = await dominios_aprendidos.registrar(
                        candidato_dominio,
                        consulta_id=consulta["id"],
                        evidencia_turno_id=evidencia_id,
                        generado_por=usuario["id"],
                        confianza=confianza_total,
                        db=db,
                    )
                except Exception:
                    logger.exception("No se pudo guardar el dominio aprendido")

            if revision:
                await evidencia.crear_validacion(
                    db,
                    consulta_id=consulta["id"],
                    evidencia_turno_id=evidencia_id,
                    motivo=motivo_revision or "confianza_baja",
                )

            await sesiones.actualizar_turno(
                turno["id"], tipo_respuesta, origen_respuesta, degradado,
                respuesta_json=salida, db=db,
            )

            await sesiones.actualizar_consulta(
                consulta["id"],
                flujo="cuestionario" if dominio else "general",
                dominio_id=conocimiento.id_dominio(dominio) if dominio else None,
                id_paciente=estado.get("paciente_id"),
                db=db,
            )

            # `aclaracion` y `dominios` mantienen la consulta abierta; el resto la cierra.
            if tipo_respuesta and tipo_respuesta not in ("aclaracion", "dominios"):
                await sesiones.cerrar_consulta(
                    consulta["id"], tipo_respuesta, db=db
                )

            await auditoria.registrar(
                {
                    "session_id": session_id,
                    "consulta_id": consulta["id"],
                    "turno_id": turno["id"],
                    "usuario_id": usuario["id"],
                    "usuario_rol": usuario["rol"],
                    "usuario_nombre": usuario["nombre"],
                    "paciente_id": estado.get("paciente_id"),
                    "dominio": dominio,
                    "consulta": body.consulta,
                    "tipo_respuesta": tipo_respuesta,
                    "especialidad_sugerida": especialidad,
                    "pruebas_sugeridas": respuesta.get("pruebas_sugeridas"),
                    "modelo_usado": getattr(
                        proveedor, "nombre_modelo", settings.MODELO_GEMINI
                    ),
                    "latencia_ms": latencia,
                    "tools_usadas": json.dumps(
                        traza.leer(),
                        ensure_ascii=False,
                    ),
                    "json_respuesta": respuesta,
                    "resultado": "degradado" if degradado else "ok",
                },
                db=db,
                idempotency_key=f"turno:{turno['id']}",
            )
    except Exception:
        logger.exception(
            "Fallo al guardar el turno de forma durable "
            "(session=%s turno=%s)", session_id, turno["id"],
        )
        raise HTTPException(
            503,
            "No se pudo guardar el turno; reintenta con el mismo peticion_id",
        )

    if candidato_dominio and dominio_id_aprendido:
        logger.info(
            "Dominio aprendido: %s (%s)",
            candidato_dominio["clave"],
            candidato_dominio["nombre"],
        )
        await dominios_aprendidos.publicar(candidato_dominio)

    try:
        await auditoria.relay_auditoria()
    except Exception:
        logger.exception("Relay de auditoría falló; se reintentará")

    return salida


@app.get("/sesiones/{session_id}")
async def ver_sesion(
    session_id: str,
    x_api_key: str | None = Header(default=None),
):
    verificar_api_key(x_api_key)
    sesion = await sesiones.obtener_sesion(session_id)
    if sesion is None:
        raise HTTPException(404, "Sesión no encontrada")

    mensajes = await sesiones.listar_mensajes(session_id, 200)
    return {"session_id": session_id, "estado": sesion["estado"], "historial": mensajes}


@app.delete("/sesiones/{session_id}", status_code=204)
async def borrar_sesion(
    session_id: str,
    x_api_key: str | None = Header(default=None),
):
    verificar_api_key(x_api_key)
    await sesiones.borrar_sesion(session_id)
    return None


@app.get("/auditoria")
async def ver_auditoria(
    request: Request,
    limite: int = 50,
    x_api_key: str | None = Header(default=None),
):
    verificar_api_key(x_api_key)
    _exigir_rol(request, ROLES_AUDITORIA)
    return await auditoria.listar(limite)


@app.get("/validaciones")
async def listar_validaciones(
    request: Request,
    estado: str | None = None,
    especialidad: str | None = None,
    dominio: str | None = None,
    confianza_min: float | None = None,
    fecha: str | None = None,
    cursor: str | None = None,
    limite: int = 20,
):
    _usuario_validacion(request)
    try:
        return await validaciones.listar(
            estado=estado,
            especialidad=especialidad,
            dominio=dominio,
            confianza_min=confianza_min,
            fecha=fecha,
            cursor=cursor,
            limite=limite,
        )
    except validaciones.MotivoRequerido as exc:
        raise HTTPException(422, str(exc))


@app.get("/validaciones/{validacion_id}")
async def detalle_validacion(validacion_id: int, request: Request):
    _usuario_validacion(request)
    datos = await validaciones.detalle(validacion_id)
    if not datos:
        raise HTTPException(404, "Validación no encontrada")
    return datos


@app.post("/validaciones/{validacion_id}/tomar")
async def tomar_validacion(validacion_id: int, request: Request):
    actor, _ = _usuario_validacion(request)
    try:
        return await validaciones.tomar(validacion_id, actor)
    except validaciones.ValidacionNoEncontrada:
        raise HTTPException(404, "Validación no encontrada")
    except validaciones.ConflictoValidacion as exc:
        raise HTTPException(409, {"error": "conflicto", **exc.detalle})


@app.post("/validaciones/{validacion_id}/decidir")
async def decidir_validacion(
    validacion_id: int, body: DecisionIn, request: Request
):
    actor, _ = _usuario_validacion(request)
    try:
        return await validaciones.decidir(
            validacion_id,
            actor,
            body.decision,
            body.motivo_codigo,
            body.comentario,
            body.version,
        )
    except validaciones.ValidacionNoEncontrada:
        raise HTTPException(404, "Validación no encontrada")
    except validaciones.MotivoRequerido as exc:
        raise HTTPException(422, str(exc))
    except validaciones.ConflictoValidacion as exc:
        raise HTTPException(409, {"error": "conflicto", **exc.detalle})


@app.post("/validaciones/{validacion_id}/visto")
async def visto_validacion(validacion_id: int, request: Request):
    actor, rol = _usuario_validacion(request)
    try:
        return await validaciones.visto(validacion_id, actor, rol)
    except validaciones.ValidacionNoEncontrada:
        raise HTTPException(404, "Validación no encontrada")


@app.get("/propuestas")
async def listar_propuestas(
    request: Request,
    estado: str | None = None,
    dominio: str | None = None,
    limite: int = 50,
):
    _usuario_validacion(request)
    return await propuestas.listar(
        estado=estado, dominio=dominio, limite=limite
    )


@app.post("/propuestas")
async def crear_propuesta(body: PropuestaIn, request: Request):
    actor, _ = _usuario_validacion(request)
    try:
        propuesta_id = await propuestas.crear(
            dominio_clave=body.dominio,
            tipo=body.tipo,
            valor=body.valor,
            clave=body.clave,
            capa_error=body.capa_error,
            generado_por=actor,
        )
    except propuestas.ConflictoPropuesta as exc:
        raise HTTPException(422, str(exc))
    return {"ok": propuesta_id is not None, "propuesta_id": propuesta_id}


@app.post("/propuestas/{propuesta_id}/aprobar")
async def aprobar_propuesta(propuesta_id: int, request: Request):
    actor, _ = _usuario_validacion(request)
    try:
        return await propuestas.aprobar(propuesta_id, actor)
    except propuestas.PropuestaNoEncontrada:
        raise HTTPException(404, "Propuesta no encontrada")
    except propuestas.Autoaprobacion as exc:
        raise HTTPException(409, str(exc))
    except propuestas.ConflictoPropuesta as exc:
        raise HTTPException(409, str(exc))


@app.post("/propuestas/{propuesta_id}/rechazar")
async def rechazar_propuesta(
    propuesta_id: int, body: RechazoIn, request: Request
):
    actor, _ = _usuario_validacion(request)
    try:
        return await propuestas.rechazar(propuesta_id, actor, body.motivo)
    except propuestas.PropuestaNoEncontrada:
        raise HTTPException(404, "Propuesta no encontrada")
    except propuestas.ConflictoPropuesta as exc:
        raise HTTPException(409, str(exc))


@app.get("/salud")
async def salud():
    con = await conectar_db()
    try:
        async with con.execute("PRAGMA foreign_key_check") as cur:
            fk = [dict(f) for f in await cur.fetchall()]
        async with con.execute(
            "SELECT id, hash FROM kb_version WHERE activa = 1 LIMIT 1"
        ) as cur:
            version = await cur.fetchone()
        async with con.execute(
            "SELECT COUNT(*) FROM validacion WHERE estado = 'pendiente'"
        ) as cur:
            pendientes = (await cur.fetchone())[0]
        async with con.execute(
            "SELECT COUNT(*) FROM propuesta_conocimiento "
            "WHERE estado = 'pendiente'"
        ) as cur:
            propuestas_pendientes = (await cur.fetchone())[0]
    finally:
        await con.close()

    return {
        "ok": not fk,
        "foreign_key_check": fk,
        "kb_version": dict(version) if version else None,
        "validaciones_pendientes": pendientes,
        "propuestas_pendientes": propuestas_pendientes,
    }


@app.get("/conocimiento")
async def ver_conocimiento(x_api_key: str | None = Header(default=None)):
    """Devuelve lo que MIDI ha aprendido (ejemplos/palabras por dominio)."""
    verificar_api_key(x_api_key)
    return cuestionario.listar_aprendido()


@app.post("/conocimiento")
async def aprender_conocimiento(
    body: ConocimientoIn,
    request: Request,
    x_api_key: str | None = Header(default=None),
):
    """Registra conocimiento nuevo como propuestas revisables."""
    verificar_api_key(x_api_key)

    if body.dominio not in cuestionario.dominios():
        raise HTTPException(status_code=404, detail="Dominio no encontrado")

    actor = (request.headers.get("X-Usuario-Id") or "").strip() or None
    creadas: list[int] = []

    if body.ejemplo:
        propuesta_id = await propuestas.crear(
            dominio_clave=body.dominio,
            tipo="ejemplo",
            valor=body.ejemplo,
            capa_error=body.capa_error,
            generado_por=actor,
        )
        if propuesta_id:
            creadas.append(propuesta_id)

    for palabra in body.palabras_clave or []:
        propuesta_id = await propuestas.crear(
            dominio_clave=body.dominio,
            tipo="palabra",
            valor=palabra,
            capa_error=body.capa_error,
            generado_por=actor,
        )
        if propuesta_id:
            creadas.append(propuesta_id)

    return {
        "ok": True,
        "dominio": body.dominio,
        "pendiente": len(creadas),
        "propuestas": creadas,
    }


@app.get("/dominios/aprendidos")
async def ver_dominios_aprendidos(
    request: Request,
    limite: int = 100,
    x_api_key: str | None = Header(default=None),
):
    """Lista los dominios creados automáticamente desde conversaciones."""
    verificar_api_key(x_api_key)
    _exigir_rol(request, ROLES_AUDITORIA)
    return await dominios_aprendidos.listar(limite)


@app.post("/dominios/{clave}/revertir")
async def revertir_dominio_aprendido(
    clave: str,
    request: Request,
    x_api_key: str | None = Header(default=None),
):
    """Desactiva un dominio aprendido y republica la KB."""
    verificar_api_key(x_api_key)
    usuario = _exigir_rol(request, ROLES_AUDITORIA)

    ok = await dominios_aprendidos.revertir(clave, usuario.get("id") or "sistema")
    if not ok:
        raise HTTPException(404, "Dominio aprendido no encontrado")
    return {"ok": True, "clave": clave}


@app.get("/memoria/similares")
async def memoria_similares(
    request: Request,
    q: str,
    k: int = 5,
    x_api_key: str | None = Header(default=None),
):
    """Memoria vectorizada: memorias del usuario más parecidas a la consulta."""
    verificar_api_key(x_api_key)
    usuario = _datos_usuario(request)
    if not usuario["id"]:
        raise HTTPException(status_code=400, detail="Usuario no identificado")

    vector = await embeddings.embed(q)
    if not vector:
        return {"ok": False, "resultados": []}

    return {
        "ok": True,
        "resultados": await memoria.buscar_similares(usuario["id"], vector, k),
    }


@app.delete("/memoria", status_code=204)
async def borrar_memoria(
    request: Request,
    id_paciente: str | None = None,
    x_api_key: str | None = Header(default=None),
):
    verificar_api_key(x_api_key)
    usuario = _datos_usuario(request)
    if not usuario["id"]:
        raise HTTPException(status_code=400, detail="Usuario no identificado")
    await memoria.borrar(usuario["id"], id_paciente)
    return None
