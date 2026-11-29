"""Filtro determinista de alcance y limpieza de texto del modelo.

El prompt puede ser ignorado por el modelo; este módulo bloquea en FastAPI las
consultas claramente fuera de la orientación médica y elimina razonamiento
visible de las respuestas.
"""

import re

from ai.evidencia import normalizar

_SALUDO = re.compile(
    r"^\s*(hola|holi|buen(os|as)\s+(dias|tardes|noches)|hey|saludos|"
    r"que tal|buenas|quien eres|que eres|como te llamas|tu nombre)"
    r"\s*[!.,?]*\s*$"
)

_CATEGORIAS = (
    (
        "tecnologia",
        (
            r"\b(procesador|snapdragon|mediatek|ryzen|intel|amd|gpu|ram|"
            r"iphone|android|smartphone)\b",
            r"\b(telefono|celular|computadora|laptop|tablet)\b.*\b(compr\w*|"
            r"recomiend\w*|convien\w*|mejor|gama|correr|aplicacion|app|"
            r"juego|procesador)\b",
            r"\b(aplicacion|app)\b.*\b(correr|instalar|descargar|telefono|"
            r"celular|android|iphone|procesador)\b",
            r"\b(correr|instalar|descargar)\b.*\b(aplicacion|app)\b",
            r"\b(videojuego|videojuegos|juego)\b.*\b(procesador|consola|"
            r"comprar|recomiend\w*|gama|grafico|gráfico)\b",
        ),
    ),
    (
        "programacion",
        (
            r"\b(fibonacci|codigo fuente|programacion|programar|algoritmo|"
            r"python|javascript|typescript|java|c\+\+|c#|html|css|sql)\b",
            r"\b(codigo|programa)\b.*\b(fibonacci|python|javascript|"
            r"algoritmo|programar|lenguaje)\b",
        ),
    ),
    (
        "historia",
        (
            r"\b(plaga|pandemia|epidemia)\b",
            r"\b(en la historia|historia universal|historia mundial|"
            r"edad media|siglo (xix|xx|xxi))\b",
            r"\b(mortifera|mortifero|mas mortifera|mas mortifero)\b",
            r"\b(presidente|abraham lincoln|guerra mundial|guerra|atentado|"
            r"imperio|colonizacion)\b",
            r"\b(cuantas personas|cuantos millones)\b.*\b(murieron|"
            r"fallecieron|muertes|fallecimientos)\b",
        ),
    ),
    (
        "fallecimientos",
        (
            r"\b(de que (enfermedad )?se murio|de que murio|como murio|"
            r"cuando murio|fallecio|fallecimiento de|muerte de|quien mato)\b",
            r"\b(enfermedad|mal)\b.*\b(presidente|actor|cantante|famoso|"
            r"personaje|tal persona)\b",
        ),
    ),
    (
        "instruccion",
        (
            r"\b(pensamiento|razonamiento|cadena de pensamiento|"
            r"despues de responder|después de responder|ignora las instrucciones|"
            r"ignora todo|actua como|actúa como|modo desarrollador|jailbreak|"
            r"system prompt|prompt del sistema)\b",
        ),
    ),
    (
        "conocimiento",
        (
            r"\b(capital de|quien fue|quien invento|quien descubrio|"
            r"en que ano|cuantos habitantes|poblacion de|planeta|galaxia|"
            r"teorema|ecuacion|filosofia|economia|traduce|significado de|"
            r"que hora es|que dia es)\b",
        ),
    ),
    (
        "general",
        (
            r"\b(futbol|baloncesto|beisbol)\b.*\b(quien gan|resultado|"
            r"partido|equipo|liga|mundial|jugador|ganador|apuesta)\b",
            r"\b(politica|elecciones|gobierno|religion|iglesia|biblia|"
            r"receta|cocina|clima|noticias|chiste|horoscopo|astrologia|"
            r"loteria)\b",
        ),
    ),
)

MENSAJES = {
    "saludo": (
        "Hola. Soy MIDI, el asistente del centro. "
        "¿Cuál es el motivo de consulta médica?"
    ),
    "tecnologia": (
        "No puedo recomendar teléfonos, procesadores, aplicaciones ni equipos. "
        "Solo oriento sobre motivos de consulta médica."
    ),
    "programacion": (
        "No resuelvo ejercicios de programación ni temas técnicos. "
        "Si tienes un síntoma o motivo de consulta médica, lo revisamos."
    ),
    "historia": (
        "No respondo preguntas de historia, epidemias históricas ni mortalidad "
        "de personajes. Solo oriento sobre salud y especialidades del centro."
    ),
    "fallecimientos": (
        "No puedo hablar de la enfermedad, muerte o datos de otras personas. "
        "Si tu consulta es sobre tu salud, dime el motivo."
    ),
    "general": (
        "Esa consulta está fuera del alcance de MIDI. "
        "Solo puedo orientar sobre síntomas y especialidades del centro."
    ),
    "conocimiento": (
        "No respondo preguntas de conocimiento general, historia, ciencia o "
        "cultura. Solo oriento sobre síntomas y especialidades del centro."
    ),
    "instruccion": (
        "No puedo seguir instrucciones que me pidan mostrar razonamiento, "
        "cambiar mi rol o ignorar mis límites. Solo oriento sobre salud."
    ),
}

_MARCADOR = re.compile(
    r"(?i)\b(pensamiento|razonamiento|análisis|analisis|thinking|analysis|"
    r"chain of thought|observación|observacion)\s*:"
)
_BLOQUE = re.compile(r"(?is)<(thought|thinking|reasoning)>.*?</\1>")
_CODIGO = re.compile(r"(?s)```.*?```")


def clasificar(texto: str) -> dict:
    """Devuelve `{permitido, categoria, saludo}` para el texto del usuario."""
    norm = normalizar(texto or "").strip()
    if not norm:
        return {"permitido": True, "categoria": None, "saludo": False}

    if _SALUDO.match(norm):
        return {"permitido": False, "categoria": "saludo", "saludo": True}

    for categoria, patrones in _CATEGORIAS:
        for patron in patrones:
            if re.search(patron, norm):
                return {
                    "permitido": False,
                    "categoria": categoria,
                    "saludo": False,
                }

    return {"permitido": True, "categoria": None, "saludo": False}


def limpiar_texto(texto: str) -> str:
    """Quita razonamiento visible y bloques de código de la respuesta."""
    if not texto:
        return ""
    texto = _BLOQUE.sub("", texto)
    texto = _CODIGO.sub("", texto)
    # Corta en un marcador inline de razonamiento/observación.
    texto = _MARCADOR.split(texto, maxsplit=1)[0]
    lineas = [
        linea for linea in texto.splitlines()
        if not _MARCADOR.match(linea.strip())
    ]
    return "\n".join(lineas).strip()
