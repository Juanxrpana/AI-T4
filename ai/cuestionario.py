"""Motor del cuestionario guiado (híbrido, determinista).

Las reglas de este módulo deciden **qué preguntar y cuándo terminar**. Gemini
solo se usa al final para redactar la orientación. La base de conocimiento
curada vive en SQLite (`storage/conocimiento.py`); los JSON de `knowledge/`
son solo semilla de migración.

Aprendizaje:
- Los ejemplos y palabras que se añaden desde `/conocimiento` se guardan en
  SQLite con `origen = 'aprendido'`. La ruta automática de aprendizaje se
  retiró: en Fase 3 todo cambio pasa por propuestas revisables.
- Las frases parecidas se reconocen por similitud de tokens aunque no
  contengan una palabra clave exacta.
"""

import re

import ai.evidencia as evidencia
from storage import conocimiento

# Alias de compatibilidad: la implementación vive en ai.evidencia.
_VACIAS = evidencia.VACIAS


def _normalizar(texto: str) -> str:
    return evidencia.normalizar(texto)


def dominios() -> dict:
    """Snapshot de la KB activa en SQLite (con respaldo JSON al arrancar)."""
    return conocimiento.snapshot_sincrono()


def _tokens(texto: str) -> set[str]:
    return evidencia.tokens(texto)


def _similitud(a: str, b: str) -> float:
    return evidencia.similitud(a, b)


_UMBRAL_EJEMPLO = 0.60

_CLAUSULAS = re.compile(
    r"[,;.]|\b(?:pero|aunque|sino|embargo)\b",
    re.IGNORECASE,
)


def _similitud_ejemplos(texto: str, ejemplos: list[str]) -> float:
    """Similitud por cláusula; una cláusula negada no activa un ejemplo."""
    mejor = 0.0
    for clausula in _CLAUSULAS.split(texto or ""):
        if not clausula.strip():
            continue
        negada = evidencia.contar_negaciones(clausula) > 0
        for ejemplo in ejemplos:
            score = 0.0 if negada else _similitud(clausula, ejemplo)
            if score > mejor:
                mejor = score
    return mejor


def detectar_candidatos(texto: str, limite: int = 3) -> list[dict]:
    """Ranking de dominios por palabra clave positiva o ejemplo parecido."""
    resultados: list[dict] = []
    for clave, cfg in dominios().items():
        if evidencia.coincide(texto, cfg.get("palabras_clave", [])):
            score = 1.0
        else:
            score = _similitud_ejemplos(texto, cfg.get("ejemplos", []))
        if score > 0:
            resultados.append({
                "dominio": clave,
                "dominio_id": cfg.get("_id"),
                "score": round(score, 4),
            })

    resultados.sort(key=lambda r: r["score"], reverse=True)
    return resultados[:limite]


def detectar_dominio(texto: str) -> str | None:
    """Primer candidato que supera el umbral de ejemplo o tiene keyword."""
    for candidato in detectar_candidatos(texto):
        if candidato["score"] >= _UMBRAL_EJEMPLO:
            return candidato["dominio"]
    return None


def aprender_ejemplo(dominio: str, frase: str) -> bool:
    """Guarda una frase real del usuario como ejemplo aprendido del dominio."""
    if dominio not in dominios():
        return False
    return conocimiento.agregar_ejemplo(dominio, frase)


def aprender_palabras(dominio: str, palabras: list[str]) -> bool:
    """Añade palabras clave manualmente al dominio."""
    if dominio not in dominios():
        return False

    agregado = False
    for palabra in palabras or []:
        if conocimiento.agregar_palabra(dominio, palabra):
            agregado = True
    return agregado


def listar_aprendido() -> dict:
    return conocimiento.listar_aprendido()


_FRASES_CAMBIO = (
    "otra cosa",
    "cambiando de tema",
    "cambio de tema",
    "ahora me pasa",
    "ahora tengo",
    "olvida lo anterior",
    "dejame contarte otra cosa",
    "déjame contarte otra cosa",
    "nuevo caso",
    "otro caso",
    "otro paciente",
    "pasemos a",
    "hablemos de",
    "tengo otro problema",
    "otro sintoma",
    "otro síntoma",
)

_FRASES_NUEVO_PACIENTE = (
    "otro paciente",
    "nuevo paciente",
    "cambiar de paciente",
    "para otro paciente",
)

# Preguntas que admiten síntomas asociados: un keyword de otro dominio puede
# ser un síntoma asociado y no un cambio de tema.
_PREGUNTAS_ASOCIADAS = {"asociados", "otros", "sintomas", "desencadenante"}

_RESPUESTA_CORTA = re.compile(
    r"^(si|sí|no|tal vez|a veces|nunca|siempre|desde|hace|\d|en |arriba|"
    r"abajo|izquierda|derecha|frente|nuca|lado|leve|moderado|fuerte|intenso|"
    r"suave)\b",
    re.IGNORECASE,
)


def _contiene_frase(texto: str, frases: tuple[str, ...]) -> bool:
    return any(frase in texto for frase in frases)


def _es_respuesta_corta(texto: str) -> bool:
    if _RESPUESTA_CORTA.match(texto):
        return True
    return len(texto.split()) <= 1


def es_cambio_de_tema(estado: dict, consulta: str) -> bool:
    """Heurística flexible para detectar que el administrador cambió de tema."""
    if not estado.get("dominio"):
        return False

    normalizado = _normalizar(consulta or "")
    if not normalizado:
        return False

    if _contiene_frase(normalizado, _FRASES_CAMBIO):
        return True

    nuevo = detectar_dominio(consulta)
    if not nuevo or nuevo == estado.get("dominio"):
        return False

    pendiente = estado.get("siguiente_pregunta")
    if pendiente in _PREGUNTAS_ASOCIADAS:
        return False

    # Una respuesta corta típica ("sí", "no", "desde ayer", "en el pecho") se
    # considera respuesta a la pregunta pendiente, no un tema nuevo.
    if _es_respuesta_corta(normalizado):
        return False

    return True


def reiniciar_estado(estado: dict, consulta: str) -> str | None:
    """Reinicia el cuestionario conservando paciente/contexto cuando aplica."""
    normalizado = _normalizar(consulta or "")
    conservar_paciente = not _contiene_frase(normalizado, _FRASES_NUEVO_PACIENTE)

    # Si el mensaje trae una cédula nueva, no arrastramos el paciente anterior.
    if conservar_paciente and re.search(r"\b[1-9][0-9]{6,7}\b", consulta or ""):
        conservar_paciente = False

    preservar = {}
    if conservar_paciente:
        for clave in (
            "paciente_id",
            "paciente_cedula",
            "paciente_nombre",
            "contexto",
            "contexto_cargado",
            "paciente_omitido",
        ):
            preservar[clave] = estado.get(clave)

    nuevo = detectar_dominio(consulta)
    estado.clear()
    if nuevo:
        estado.update(nueva_sesion(nuevo, consulta))
    else:
        estado.update({
            "dominio": None,
            "motivo": consulta,
            "preguntas_hechas": [],
            "respuestas": {},
            "siguiente_pregunta": None,
            "completo": False,
            "preguntas_generales": 0,
        })

    for clave, valor in preservar.items():
        if valor is not None:
            estado[clave] = valor

    return nuevo


def nueva_sesion(dominio: str, motivo: str) -> dict:
    return {
        "dominio": dominio,
        "motivo": motivo,
        "paciente_id": None,
        "paciente_cedula": None,
        "paciente_nombre": None,
        "preguntas_hechas": [],
        "respuestas": {},
        "siguiente_pregunta": None,
        "contexto": {"controles": [], "patologias": []},
        "contexto_cargado": False,
        "completo": False,
    }


def hay_alarma(texto: str, dominio: str) -> bool:
    cfg = dominios().get(dominio, {})
    return evidencia.hay_alarma(texto, cfg.get("senal_alarma", []))


def proxima_pregunta(estado: dict) -> dict | None:
    cfg = dominios().get(estado.get("dominio"), {})
    hechas = set(estado.get("preguntas_hechas", []))

    if len(hechas) >= cfg.get("max_preguntas", 5):
        return None

    for pregunta in cfg.get("preguntas", []):
        if pregunta["id"] not in hechas:
            return pregunta

    return None


def registrar_respuesta(estado: dict, texto: str) -> None:
    pregunta = estado.get("siguiente_pregunta")
    if not pregunta:
        return
    estado.setdefault("respuestas", {})[pregunta] = texto
    estado.setdefault("preguntas_hechas", []).append(pregunta)
    estado["siguiente_pregunta"] = None


def es_suficiente(estado: dict) -> bool:
    cfg = dominios().get(estado.get("dominio"), {})
    return len(estado.get("preguntas_hechas", [])) >= cfg.get("min_preguntas", 3)


def progreso(estado: dict) -> int:
    cfg = dominios().get(estado.get("dominio"), {})
    minimo = max(1, cfg.get("min_preguntas", 3))
    hechas = len(estado.get("preguntas_hechas", []))
    return min(100, int(round(100 * hechas / minimo)))


def especialidad_candidata(estado: dict, catalogo: list[dict]) -> str | None:
    cfg = dominios().get(estado.get("dominio"), {})
    disponibles = {_normalizar(c.get("nombre", "")): c.get("nombre") for c in catalogo}

    for nombre in cfg.get("especialidades", []):
        real = disponibles.get(_normalizar(nombre))
        if real:
            return real

    return disponibles.get(_normalizar("CONSULTA GENERAL"))


def resumen_contexto(contexto: dict) -> str:
    partes: list[str] = []

    patologias = contexto.get("patologias", [])
    if patologias:
        nombres = sorted({p.get("nombre_patologia", "").strip() for p in patologias if p.get("nombre_patologia")})
        if nombres:
            partes.append("Patologías: " + ", ".join(nombres))

    controles = contexto.get("controles", [])
    if controles:
        lineas = []
        for c in controles[:5]:
            fecha = (c.get("fecha_control") or "")[:10]
            diag = (c.get("diagnostico") or "").strip()
            meds = (c.get("medicamentosRecetados") or "").strip()
            sintomas = (c.get("sintomas") or "").strip()
            detalle = f"- {fecha}: diagnóstico previo '{diag}'"
            if sintomas:
                detalle += f"; síntomas: {sintomas}"
            if meds:
                detalle += f"; medicamentos indicados antes: {meds}"
            lineas.append(detalle)
        partes.append("Controles previos:\n" + "\n".join(lineas))

    return "\n".join(partes) if partes else "Sin antecedentes registrados en los últimos meses."


def construir_ficha(
    estado: dict,
    contexto: dict,
    catalogo: list[dict],
    recuerdos: list[str] | None = None,
) -> str:
    cfg = dominios().get(estado.get("dominio"), {})
    preguntas = {p["id"]: p["texto"] for p in cfg.get("preguntas", [])}

    respuestas = []
    for qid, valor in estado.get("respuestas", {}).items():
        respuestas.append(f"- {preguntas.get(qid, qid)}: {valor}")

    paciente = estado.get("paciente_nombre") or "No identificado"
    especialidad = especialidad_candidata(estado, catalogo) or "no determinada"

    texto = (
        "FICHA CLÍNICA COMPLETA. No hagas más preguntas: redacta la orientación final.\n"
        f"Dominio: {cfg.get('nombre', estado.get('dominio'))}\n"
        f"Paciente: {paciente}\n"
        f"Motivo inicial: {estado.get('motivo', '')}\n"
        "Respuestas del cuestionario:\n"
        + ("\n".join(respuestas) if respuestas else "- (sin respuestas)")
        + "\nAntecedentes del paciente:\n"
        + resumen_contexto(contexto)
    )

    if recuerdos:
        texto += "\nRecuerdos relevantes de consultas previas:\n" + "\n".join(
            f"- {r}" for r in recuerdos
        )

    return (
        texto
        + "\nEspecialidad candidata del catálogo: "
        + especialidad
        + "\nPruebas orientativas del dominio: "
        + ", ".join(cfg.get("pruebas", []))
    )
