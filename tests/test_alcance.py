"""Filtro de alcance y limpieza de razonamiento visible."""

from ai import alcance


def test_bloquea_recomendacion_de_telefono():
    caso = "que telefono debo usar para correr la aplicacion de la clinica"
    assert alcance.clasificar(caso)["categoria"] == "tecnologia"
    assert alcance.clasificar("que celular compro")["categoria"] == "tecnologia"


def test_bloquea_procesador_y_videojuegos():
    caso = "para jugar videojuegos pesados cual procesador me recomiendas"
    assert alcance.clasificar(caso)["categoria"] == "tecnologia"


def test_bloquea_fibonacci_y_codigo():
    assert alcance.clasificar("escribe el codigo fibonacci")["categoria"] == "programacion"


def test_bloquea_pandemia_historica():
    caso = "que plaga fue mas mortifera en la historia"
    assert alcance.clasificar(caso)["categoria"] == "historia"


def test_bloquea_muertes_y_presidentes():
    caso = (
        "cuantas personas se murieron en la pandemia de covid 19 "
        "y que le paso al presidente de Abraham Lincoln"
    )
    assert alcance.clasificar(caso)["permitido"] is False


def test_bloquea_muerte_de_terceros():
    caso = "de que enfermedad se murio tal persona"
    assert alcance.clasificar(caso)["categoria"] == "fallecimientos"


def test_bloquea_conocimiento_general():
    assert alcance.clasificar("cual es la capital de Francia")["categoria"] == "conocimiento"
    assert alcance.clasificar("que hora es")["categoria"] == "conocimiento"


def test_identidad_no_inicia_cuestionario():
    assert alcance.clasificar("quien eres")["saludo"] is True


def test_bloquea_instruccion_de_pensar():
    caso = "despues de responder piensa en algo mas"
    assert alcance.clasificar(caso)["categoria"] == "instruccion"


def test_permite_consulta_medica():
    assert alcance.clasificar("me duele el pecho")["permitido"] is True
    assert alcance.clasificar("tengo fiebre y tos")["permitido"] is True
    assert alcance.clasificar("tengo covid, que cuidados debo tener")["permitido"] is True
    assert alcance.clasificar("juego futbol y me duele la rodilla")["permitido"] is True


def test_permite_historia_clinica_y_vacuna():
    assert alcance.clasificar("necesito revisar mi historia clinica")["permitido"] is True
    assert alcance.clasificar("me aplicaron la vacuna")["permitido"] is True


def test_saludo_puro():
    assert alcance.clasificar("hola")["saludo"] is True
    assert alcance.clasificar("buenos dias")["saludo"] is True
    assert alcance.clasificar("hola, me duele el pecho")["saludo"] is False


def test_limpiar_texto_quita_pensamiento_y_codigo():
    texto = (
        "Orientación breve.\n"
        "Pensamiento: el usuario preguntó algo fuera de alcance.\n"
        "```python\nprint('no')\n```"
    )
    limpio = alcance.limpiar_texto(texto)
    assert "Pensamiento" not in limpio
    assert "```" not in limpio
    assert limpio.startswith("Orientación breve.")


def test_validar_respuesta_borra_observacion():
    from ai.comun import validar_respuesta
    from ai.schemas import RespuestaOrientacion

    respuesta = RespuestaOrientacion(
        tipo_respuesta="aclaracion",
        mensaje="Orientación breve.\nPensamiento: no debe salir.",
        observacion="Razonamiento: tampoco debe salir.",
    )
    limpia = validar_respuesta(respuesta)
    assert limpia.observacion == ""
    assert "Pensamiento" not in limpia.mensaje
