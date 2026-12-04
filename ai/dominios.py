"""Aprendizaje automático de dominios clínicos desde el flujo general.

No hay dominios escritos en código. El candidato se construye con lo que ya
recogió la conversación (motivo, preguntas y respuestas, orientación final) y
se guarda en las tablas normalizadas de la KB.

Reglas:
- Solo se aprende al cerrar la entrevista general, con al menos `min_preguntas`
  respuestas y una orientación clínica.
- El motivo debe ser clínico, no un saludo, navegación o tema benigno.
- El dominio debe traer nombre, especialidad médica y palabras clave; sin eso
  no se crea.
- Se descarta si su vocabulario ya está cubierto por un dominio existente
  (cobertura >= `similitud_duplicado`, por defecto 0.65).
"""

import re

import ai.alcance as alcance
import ai.evidencia as evidencia
import ai.guard as guard

# Verbos y muletillas que no describen una entidad clínica.
GENERICOS = {
    "duele",
    "duelen",
    "molesta",
    "molestan",
    "siento",
    "siente",
    "empezo",
    "comenzo",
    "inicio",
    "algo",
    "cosa",
    "cosas",
    "aqui",
    "ahi",
    "ahora",
    "hola",
    "buenas",
    "buenos",
    "tardes",
    "noches",
    "gracias",
    "saludos",
    "necesito",
    "necesita",
    "quiero",
    "quisiera",
    "informacion",
    "general",
    "sobre",
    "ayuda",
    "favor",
    "podria",
    "puede",
    "puedes",
}

# Palabras que delatan una frase administrativa, no un cuadro clínico.
PROHIBIDOS = (
    "consulta",
    "cita",
    "paciente",
    "hola",
    "gracias",
    "turno",
    "modulo",
    "sistema",
    "agenda",
)

MIN_NOMBRE = 3
MAX_NOMBRE = 60
MAX_PALABRAS = 8
MAX_SENALES = 8
MAX_PREGUNTAS = 5
MAX_LISTA = 6
MIN_PREGUNTAS = 2

# Una sola palabra solo vale si es un diagnóstico concreto, no un síntoma vago.
NOMBRES_GENERICOS = {
    "dolor",
    "fiebre",
    "tos",
    "gripe",
    "gripa",
    "malestar",
    "sintoma",
    "sintomas",
    "enfermedad",
    "molestia",
}


def tokens_clinicos(texto: str) -> set[str]:
    """Palabras significativas de 3+ letras, sin stopwords ni muletillas."""
    return {
        token
        for token, _, _ in evidencia.tokenizar(texto or "")
        if len(token) >= 3
        and not token.isdigit()
        and token not in evidencia.VACIAS
        and token not in GENERICOS
        and token not in PROHIBIDOS
    }


def cobertura(candidato: str, vocabulario: str) -> float:
    """Fracción de palabras clínicas del candidato ya presentes en el dominio.

    Asimétrica a propósito: mide si el candidato queda cubierto por un dominio
    existente, aunque el dominio tenga muchas más palabras.
    """
    propios = tokens_clinicos(candidato)
    if not propios:
        return 0.0
    ajenos = tokens_clinicos(vocabulario)
    return len(propios & ajenos) / len(propios)


def clave_desde(nombre: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "_", evidencia.normalizar(nombre or "")).strip("_")
    base = base[:48].strip("_")
    if not base:
        return ""
    if base[0].isdigit():
        base = f"dom_{base}"
    return base


def _limpio(valor, maximo: int = 160) -> str:
    return guard.sanitizar_texto(str(valor or ""), maximo=maximo)


def _lista(valores, maximo: int, largo: int = 160) -> list[str]:
    vistos: set[str] = set()
    salida: list[str] = []
    for valor in valores or []:
        texto = _limpio(valor, largo)
        if len(texto) < 3:
            continue
        norm = evidencia.normalizar(texto)
        if not norm or norm in vistos:
            continue
        vistos.add(norm)
        salida.append(texto)
        if len(salida) >= maximo:
            break
    return salida


def _nombre_valido(nombre: str) -> bool:
    if not (MIN_NOMBRE <= len(nombre) <= MAX_NOMBRE):
        return False
    norm = evidencia.normalizar(nombre)
    if any(palabra in norm for palabra in PROHIBIDOS):
        return False
    tokens = tokens_clinicos(nombre)
    if len(tokens) >= 2:
        return True
    # Diagnósticos de una sola palabra: migraña, lumbalgia, rinitis...
    return bool(tokens) and len(next(iter(tokens))) >= 6 and not (
        tokens & NOMBRES_GENERICOS
    )


def _especialidad_valida(nombre: str) -> bool:
    if not (3 <= len(nombre) <= 50):
        return False
    if not re.fullmatch(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ /-]+", nombre):
        return False
    return evidencia.normalizar(nombre) not in {"consulta general", "cita", "agenda"}


def buscar_duplicado(candidato: dict, dominios: dict, umbral: float) -> str | None:
    """Clave del dominio existente que ya cubre al candidato, o None."""
    texto = " ".join(
        [candidato["nombre"], candidato["motivo"], *candidato["palabras_clave"]]
    )
    nombre_norm = evidencia.normalizar(candidato["nombre"])
    for clave, cfg in (dominios or {}).items():
        if clave == candidato["clave"]:
            return clave
        if evidencia.normalizar(cfg.get("nombre", "")) == nombre_norm:
            return clave
        vocabulario = " ".join(
            [
                cfg.get("nombre", ""),
                *cfg.get("palabras_clave", []),
                *cfg.get("ejemplos", []),
            ]
        )
        if cobertura(texto, vocabulario) >= umbral:
            return clave
    return None


def construir_candidato(
    estado: dict,
    respuesta: dict,
    dominios: dict,
    config: dict | None = None,
    diagnostico: list[str] | None = None,
) -> dict | None:
    """Define un dominio nuevo a partir del cierre del flujo general."""

    def _no(motivo: str):
        if diagnostico is not None:
            diagnostico.append(motivo)
        return None

    cfg = config or {}
    if str(cfg.get("activo", "1")).strip().lower() not in {"1", "true", "si", "sí"}:
        return _no("aprendizaje desactivado")

    if respuesta.get("tipo_respuesta") not in {"orientacion", "derivar", "catalogo"}:
        return _no(f"tipo_respuesta={respuesta.get('tipo_respuesta')}")

    try:
        min_preguntas = max(MIN_PREGUNTAS, int(cfg.get("min_preguntas", 3)))
        umbral = float(cfg.get("similitud_duplicado", 0.65))
        max_conversacion = max(1, int(cfg.get("max_por_conversacion", 1)))
    except (TypeError, ValueError):
        min_preguntas, umbral, max_conversacion = 3, 0.65, 1

    if int(estado.get("dominios_aprendidos", 0)) >= max_conversacion:
        return _no("límite por conversación")

    bloque = respuesta.get("dominio_aprendido")
    if not isinstance(bloque, dict):
        return _no("sin bloque dominio_aprendido")

    motivo = _limpio(estado.get("motivo_general") or "", 300)
    if not tokens_clinicos(motivo):
        return _no("motivo sin palabras clínicas")
    clasificacion = alcance.clasificar(motivo)
    if not clasificacion.get("permitido") or clasificacion.get("saludo"):
        return _no("motivo fuera de alcance")
    if guard.detectar_benigno(motivo):
        return _no("motivo benigno")

    qa = [p for p in estado.get("qa_general") or [] if isinstance(p, dict)]
    preguntas = _lista([p.get("pregunta") for p in qa], MAX_PREGUNTAS, 200)
    if len(preguntas) < min_preguntas:
        # Sin entrevista previa (el usuario describió todo en un mensaje), el
        # modelo propone las preguntas del cuestionario en el bloque.
        propuestas = bloque.get("preguntas")
        if isinstance(propuestas, list):
            textos = []
            for propuesta in propuestas:
                if isinstance(propuesta, str):
                    textos.append(propuesta)
                elif isinstance(propuesta, dict):
                    texto = (
                        propuesta.get("texto")
                        or propuesta.get("pregunta")
                        or propuesta.get("descripcion")
                    )
                    if isinstance(texto, str):
                        textos.append(texto)
            preguntas = _lista(textos, MAX_PREGUNTAS, 200)
    if len(preguntas) < min_preguntas:
        return _no(f"preguntas insuficientes ({len(preguntas)}/{min_preguntas})")

    nombre = _limpio(bloque.get("nombre"), MAX_NOMBRE)
    if nombre and nombre[0].islower():
        nombre = nombre[0].upper() + nombre[1:]
    if not _nombre_valido(nombre):
        return _no(f"nombre inválido: {nombre!r}")

    especialidad = _limpio(bloque.get("especialidad"), 50)
    if not _especialidad_valida(especialidad):
        return _no(f"especialidad inválida: {especialidad!r}")

    palabras = _lista(
        [
            nombre,
            motivo,
            *(
                bloque.get("palabras_clave")
                if isinstance(bloque.get("palabras_clave"), list)
                else []
            ),
        ],
        MAX_PALABRAS,
    )
    if len(tokens_clinicos(" ".join(palabras))) < 2:
        return _no("palabras clave insuficientes")

    clave = clave_desde(nombre)
    if not re.fullmatch(r"[a-z][a-z0-9_]{2,47}", clave or ""):
        return _no(f"clave inválida: {clave!r}")

    candidato = {
        "clave": clave,
        "nombre": nombre,
        "motivo": motivo,
        "especialidades": [especialidad],
        "palabras_clave": palabras,
        "senal_alarma": _lista(
            bloque.get("senal_alarma")
            if isinstance(bloque.get("senal_alarma"), list)
            else [],
            MAX_SENALES,
        ),
        "posibles_asociaciones": _lista(
            respuesta.get("posibles_asociaciones"), MAX_LISTA, 300
        ),
        "a_descartar": _lista(respuesta.get("a_descartar"), MAX_LISTA, 300),
        "pruebas": _lista(respuesta.get("pruebas_sugeridas"), MAX_LISTA, 300),
        "preguntas": [
            {"clave": f"p{indice}", "texto": texto}
            for indice, texto in enumerate(preguntas, start=1)
        ],
        "ejemplos": [motivo],
        "min_preguntas": min(3, len(preguntas)),
        "max_preguntas": len(preguntas),
    }

    # El bloque lo redacta el modelo: no debe arrastrar instrucciones ni fugas.
    texto_bloque = " ".join(
        [
            candidato["nombre"],
            *candidato["especialidades"],
            *candidato["palabras_clave"],
            *candidato["senal_alarma"],
        ]
    )
    if guard.detectar_ataque(texto_bloque):
        return _no("bloque con contenido de ataque")

    duplicado = buscar_duplicado(candidato, dominios, umbral)
    if duplicado:
        return _no(f"duplicado de {duplicado}")
    return candidato
