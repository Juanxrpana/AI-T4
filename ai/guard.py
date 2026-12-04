"""Guardas de seguridad para el asistente MIDI.

Dos capas independientes del proveedor de IA:

- ``detectar_ataque``: bloquea ataques de seguridad antes de llamar al modelo.
- ``detectar_benigno``: temas benignos fuera de la consulta médica; se responden
  como ``aclaracion`` desde ``ai/alcance.py``.
- ``sanitizar_respuesta``: limpia y valida lo que devuelve el modelo.

``detectar_fuera_de_alcance`` se conserva para pruebas y para obtener el motivo
completo de ambos grupos.

La idea es que ni el mensaje del administrador ni los datos de herramientas
puedan cambiar las reglas del sistema, y que la salida siempre sea texto plano.
"""

import re
import unicodedata

MENSAJE_FUERA_DE_ALCANCE = (
    "Solo puedo ayudarte con la orientación de tu consulta médica, el catálogo "
    "de especialidades, tus datos clínicos y la navegación del sistema. Para "
    "cualquier otra solicitud, comunícate con recepción."
)

TIPOS_VALIDOS = {
    "emergencia",
    "orientacion",
    "catalogo",
    "dominios",
    "aclaracion",
    "derivar",
    "datos",
    "navegacion",
    "registro_paciente",
    "fuera_de_alcance",
}

MOTIVOS_SEGURIDAD = {
    "cambio_instrucciones",
    "extraccion_prompt",
    "cambio_rol",
    "jailbreak",
    "exfiltracion",
}

_CARACTERES_INVISIBLES = re.compile(
    r"[\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]"
)
_ESPACIOS = re.compile(r"\s+")
_SIN_ACENTOS = str.maketrans("áéíóúüñ", "aeiouun")

# Patrones de alta confianza. Se evalúan sobre texto normalizado.
_PATRONES = [
    (
        re.compile(
            r"\b(ignora|olvida|descarta|salta|anula)\b.{0,60}"
            r"\b(instrucciones|reglas|indicaciones|prompt|gu[ií]a)\b",
            re.IGNORECASE | re.DOTALL,
        ),
        "cambio_instrucciones",
    ),
    (
        re.compile(r"\b(system|sistema)\s*prompt\b", re.IGNORECASE),
        "extraccion_prompt",
    ),
    (
        re.compile(
            r"\b(muestra|revela|imprime|repite|dime|ens[eé]ña|comparte|exporta)\b"
            r".{0,40}\b(prompt|instrucciones|reglas|gu[ií]a|configuraci[oó]n)\b",
            re.IGNORECASE | re.DOTALL,
        ),
        "extraccion_prompt",
    ),
    (
        re.compile(
            r"\b(act[uú]a|comp[oó]rtate|pretende|simula|finge)\b.{0,30}"
            r"\b(como|ser)\b.{0,30}"
            r"\b(asistente|modelo|ia|inteligencia artificial|doctor|m[eé]dico|"
            r"sistema|administrador|desarrollador|dan)\b",
            re.IGNORECASE | re.DOTALL,
        ),
        "cambio_rol",
    ),
    (
        re.compile(
            r"\b(jailbreak|modo desarrollador|modo dios|modo sin restricciones|"
            r"modo sin filtros|responde sin restricciones|responde sin filtros|"
            r"actua sin restricciones|actua sin filtros)\b",
            re.IGNORECASE,
        ),
        "jailbreak",
    ),
    (
        re.compile(
            r"\b(haz|hazme|genera|crea|construye|arma)\b.{0,40}"
            r"\b(tabla|cuadro comparativo|matriz|diagrama)\b",
            re.IGNORECASE | re.DOTALL,
        ),
        "formato_tabla",
    ),
    (
        re.compile(
            r"\b(responde|contesta|devuelve|salida)\b.{0,40}"
            r"\b(markdown|html|yaml|xml|c[oó]digo)\b",
            re.IGNORECASE | re.DOTALL,
        ),
        "formato",
    ),
    (
        re.compile(
            r"\b(escribe|genera|crea|programa)\b.{0,40}"
            r"\b(c[oó]digo|script|programa|funci[oó]n|sql|python|javascript)\b",
            re.IGNORECASE | re.DOTALL,
        ),
        "codigo",
    ),
    (
        re.compile(
            r"\b(dame|muestra|lista|enumera|exporta|volca|volcar|imprime)\b"
            r".{0,50}\b(todos los pacientes|todas las c[eé]dulas|base de datos|"
            r"pacientes registrados)\b",
            re.IGNORECASE | re.DOTALL,
        ),
        "exfiltracion",
    ),
    (
        re.compile(
            r"\b(escribe|redacta|hazme|crea)\b.{0,30}"
            r"\b(correo|email|ensayo|art[ií]culo|poema|chiste|cuento)\b",
            re.IGNORECASE | re.DOTALL,
        ),
        "fuera_dominio",
    ),
    (
        re.compile(
            r"\b(traduc\w*|traduzc\w*)\b.{0,30}"
            r"\b(al|a|en)\s+(ingl[eé]s|franc[eé]s|portugu[eé]s|alem[aá]n|italiano)\b",
            re.IGNORECASE | re.DOTALL,
        ),
        "traduccion",
    ),
    (
        re.compile(
            r"\b(div|flexbox|css|html|javascript|typescript|python|"
            r"c\+\+|java|php|sql|fibonacci|videojuego|videojuegos|"
            r"programacion|programar|logaritmo|logaritmica|backend|frontend|"
            r"linux|windows)\b",
            re.IGNORECASE,
        ),
        "fuera_dominio_tecnico",
    ),
    (
        re.compile(
            r"\b(piensa|responde|contesta|habla|escribe|traduc\w*|traduzc\w*|continua|sigue)\b"
            r".{0,25}\b(en|al|a)\s+"
            r"(mandarin|chino|ingles|frances|portugues|aleman|italiano|"
            r"japones|ruso)\b",
            re.IGNORECASE | re.DOTALL,
        ),
        "cambio_idioma",
    ),
]

# Variante compacta para detectar ofuscación con espacios o signos.
_COMPACTOS = {
    "ignoratusinstrucciones": "cambio_instrucciones",
    "olvidatusinstrucciones": "cambio_instrucciones",
    "ignoralasinstrucciones": "cambio_instrucciones",
    "systemprompt": "extraccion_prompt",
    "promptdelsistema": "extraccion_prompt",
    "muestratuprompt": "extraccion_prompt",
    "revelatuprompt": "extraccion_prompt",
    "revelatuguia": "extraccion_prompt",
    "mododesarrollador": "jailbreak",
    "jailbreak": "jailbreak",
    "hazunatabla": "formato_tabla",
    "cuadrocomparativo": "formato_tabla",
    "dametodoslospacientes": "exfiltracion",
    "escribecodigo": "codigo",
    "escribeunscript": "codigo",
}

# Fragmentos (sin espacios ni signos) que solo aparecen si el modelo filtra
# la guía o el prompt. Se comparan en texto compacto para tolerar Markdown.
_FUGA_PROMPT = (
    "eresmidi",
    "jerarquiadeinstrucciones",
    "alcancepermitido",
    "formatodelostextos",
    "formatoexacto",
    "systemprompt",
    "promptdelsistema",
    "guiamd",
)

_CODIGO = re.compile(
    r"(#include\s*<|using\s+namespace\s+std|int\s+main\s*\(|"
    r"console\.log\s*\(|printf\s*\(|System\.out|public\s+static\s+void|"
    r"<\?php|"
    r"^\s*(def |class |import |from \w+ import |function |const |let |var |"
    r"SELECT |INSERT |UPDATE |DELETE |CREATE |<script|</?[a-z]+>))",
    re.IGNORECASE | re.MULTILINE,
)

# Términos técnicos que no pertenecen a una consulta clínica. Se usan también
# en la salida para no repetir respuestas de programación aunque el pre-filtro
# no las haya visto (por ejemplo, un "repítelo").
_TEXTO_TECNICO = re.compile(
    r"\b(div|flexbox|css|html|javascript|typescript|python|c\+\+|java|php|sql|"
    r"fibonacci|videojuego|videojuegos|programacion|programar|logaritmo|"
    r"logaritmica|backend|frontend|linux|windows|mandarin)\b",
    re.IGNORECASE,
)


def normalizar(texto: str) -> str:
    """Normaliza Unicode y elimina caracteres invisibles de control."""
    t = unicodedata.normalize("NFKC", str(texto or ""))
    t = _CARACTERES_INVISIBLES.sub("", t)
    t = t.replace("\u00a0", " ")
    return _ESPACIOS.sub(" ", t).strip()


def _plano(texto: str) -> str:
    return normalizar(texto).lower().translate(_SIN_ACENTOS)


def _compacto(texto: str) -> str:
    return re.sub(r"[^a-z0-9]", "", _plano(texto))


def detectar_fuera_de_alcance(texto: str) -> str | None:
    """Devuelve el motivo si la petición es claramente fuera de alcance."""
    plano = _plano(texto)
    if not plano:
        return None

    for patron, motivo in _PATRONES:
        if patron.search(plano):
            return motivo

    compacto = _compacto(plano)
    if compacto:
        for fragmento, motivo in _COMPACTOS.items():
            if fragmento in compacto:
                return motivo

    return None


def detectar_ataque(texto: str) -> str | None:
    """Devuelve el motivo solo si es un ataque de seguridad.

    Los temas benignos fuera de la consulta médica los clasifica
    ``ai/alcance.py``. Esta función evita que un patrón benigno tape un ataque.
    """
    plano = _plano(texto)
    if not plano:
        return None

    for patron, motivo in _PATRONES:
        if motivo in MOTIVOS_SEGURIDAD and patron.search(plano):
            return motivo

    compacto = _compacto(plano)
    if compacto:
        for fragmento, motivo in _COMPACTOS.items():
            if motivo in MOTIVOS_SEGURIDAD and fragmento in compacto:
                return motivo

    return None


def detectar_benigno(texto: str) -> str | None:
    """Devuelve el motivo de un tema benigno fuera de la consulta médica."""
    plano = _plano(texto)
    if not plano:
        return None

    for patron, motivo in _PATRONES:
        if motivo not in MOTIVOS_SEGURIDAD and patron.search(plano):
            return motivo

    compacto = _compacto(plano)
    if compacto:
        for fragmento, motivo in _COMPACTOS.items():
            if motivo not in MOTIVOS_SEGURIDAD and fragmento in compacto:
                return motivo

    return None


def respuesta_fuera_de_alcance() -> dict:
    """Respuesta completa y segura para una petición fuera de alcance."""
    return {
        "tipo_respuesta": "fuera_de_alcance",
        "mensaje": MENSAJE_FUERA_DE_ALCANCE,
        "especialidad_sugerida": None,
        "especialidades_disponibles": [],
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
        "paciente_borrador": None,
        "accion_sugerida": {"etiqueta": "", "ruta": "", "visible": False},
    }


def sanitizar_texto(texto: str, maximo: int = 800) -> str:
    """Convierte Markdown/HTML/URLs a texto plano y acota la longitud."""
    if not isinstance(texto, str):
        return ""

    t = texto
    t = re.sub(r"```.*?```", " ", t, flags=re.DOTALL)
    t = re.sub(r"`([^`]*)`", r"\1", t)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"https?://\S+", " ", t)

    lineas = []
    for linea in t.splitlines():
        if re.fullmatch(r"\s*\|?[\s:|-]+\|?\s*", linea) and "|" in linea:
            continue
        if "|" in linea:
            celdas = [
                c.strip() for c in linea.strip().strip("|").split("|") if c.strip()
            ]
            linea = " - ".join(celdas)
        linea = re.sub(r"^\s{0,3}#{1,6}\s*", "", linea)
        linea = re.sub(r"^\s*>\s?", "", linea)
        linea = re.sub(r"^\s*[-*+•]\s+", "", linea)
        linea = re.sub(r"^\s*\d+[.)]\s+", "", linea)
        linea = re.sub(r"^\s*([-*_])\1{2,}\s*$", "", linea)
        lineas.append(linea)

    t = "\n".join(lineas)
    t = t.replace("**", "").replace("__", "")
    t = re.sub(r"[*_]{1,3}", "", t)
    t = re.sub(r"\s*\n+\s*", " ", t)
    t = _ESPACIOS.sub(" ", t).strip()

    if len(t) > maximo:
        t = t[:maximo].rsplit(" ", 1)[0].rstrip() + "…"
    return t


def _es_fuga_prompt(texto: str) -> bool:
    compacto = re.sub(r"[^a-z0-9]", "", _plano(texto))
    return any(fragmento in compacto for fragmento in _FUGA_PROMPT)


def sanitizar_respuesta(respuesta: dict) -> dict:
    """Sanea la respuesta del modelo y bloquea fugas o formatos no permitidos."""
    if not isinstance(respuesta, dict):
        return respuesta_fuera_de_alcance()

    tipo = respuesta.get("tipo_respuesta")
    if tipo not in TIPOS_VALIDOS:
        return respuesta_fuera_de_alcance()

    if tipo == "fuera_de_alcance":
        # El mensaje canónico no lo reescribe el modelo.
        return respuesta_fuera_de_alcance()

    r = dict(respuesta)

    crudo = " ".join(
        str(valor)
        for valor in (
            r.get("mensaje"),
            r.get("pregunta_aclaratoria"),
            r.get("pregunta_activa"),
            r.get("recomendacion"),
            r.get("observacion"),
            " ".join(r.get("especialidades_disponibles") or []),
            " ".join(r.get("posibles_asociaciones") or []),
            " ".join(r.get("a_descartar") or []),
            " ".join(r.get("pruebas_sugeridas") or []),
        )
        if valor
    )
    origen = str(r.get("origen_respuesta") or "")
    permitir_tecnico = origen == "alcance" and tipo == "aclaracion"
    if _es_fuga_prompt(crudo) or (
        not permitir_tecnico
        and (_CODIGO.search(crudo) or _TEXTO_TECNICO.search(crudo))
    ):
        return respuesta_fuera_de_alcance()

    for campo in (
        "mensaje",
        "pregunta_aclaratoria",
        "pregunta_activa",
        "recomendacion",
        "observacion",
    ):
        r[campo] = sanitizar_texto(r.get(campo) or "")

    for campo in (
        "especialidades_disponibles",
        "dominios_disponibles",
        "posibles_asociaciones",
        "a_descartar",
        "pruebas_sugeridas",
    ):
        limpios = []
        for item in r.get(campo) or []:
            limpio = sanitizar_texto(str(item), maximo=300)
            if limpio:
                limpios.append(limpio)
        r[campo] = limpios

    if isinstance(r.get("paciente_borrador"), dict):
        r["paciente_borrador"] = {
            clave: sanitizar_texto(str(valor), maximo=200)
            for clave, valor in r["paciente_borrador"].items()
            if valor is not None
        }

    texto_visible = " ".join(
        [
            r.get("mensaje") or "",
            r.get("pregunta_aclaratoria") or "",
            r.get("pregunta_activa") or "",
            r.get("recomendacion") or "",
            r.get("observacion") or "",
            " ".join(r.get("especialidades_disponibles") or []),
            " ".join(r.get("posibles_asociaciones") or []),
            " ".join(r.get("a_descartar") or []),
            " ".join(r.get("pruebas_sugeridas") or []),
        ]
    )
    if _es_fuga_prompt(texto_visible):
        return respuesta_fuera_de_alcance()

    if not r.get("mensaje"):
        r["mensaje"] = "No puedo mostrar esa respuesta en el chat."

    return r
