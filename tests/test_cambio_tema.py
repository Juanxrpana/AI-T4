"""Tests del reinicio de cuestionario cuando cambia el tema."""

from ai import cuestionario


def _estado(dominio="fiebre", motivo="tengo fiebre", pendiente="duracion"):
    estado = cuestionario.nueva_sesion(dominio, motivo)
    estado["siguiente_pregunta"] = pendiente
    estado["respuestas"] = {"duracion": "2 días"}
    estado["preguntas_hechas"] = ["duracion"]
    return estado


def test_cambio_explicito_de_tema():
    estado = _estado()

    assert cuestionario.es_cambio_de_tema(
        estado, "otra cosa, ahora me duele el pecho"
    )


def test_cambio_por_dominio_nuevo():
    estado = _estado()

    assert cuestionario.es_cambio_de_tema(
        estado, "me duele el pecho desde ayer"
    )


def test_respuesta_corta_no_es_cambio_de_tema():
    estado = _estado()

    assert not cuestionario.es_cambio_de_tema(estado, "desde ayer")
    assert not cuestionario.es_cambio_de_tema(estado, "sí")
    assert not cuestionario.es_cambio_de_tema(estado, "7")


def test_sintoma_asociado_no_es_cambio_de_tema():
    estado = _estado(pendiente="asociados")

    assert not cuestionario.es_cambio_de_tema(estado, "manchas en la piel")


def test_reiniciar_conserva_paciente_y_limpia_cuestionario():
    estado = _estado()
    estado["paciente_id"] = 7
    estado["paciente_cedula"] = "12345678"
    estado["paciente_nombre"] = "Ana Pérez"
    estado["contexto"] = {"controles": [{"diagnostico": "Asma"}], "patologias": []}
    estado["contexto_cargado"] = True

    nuevo = cuestionario.reiniciar_estado(estado, "me duele el pecho")

    assert nuevo == "dolor_toracico"
    assert estado["dominio"] == "dolor_toracico"
    assert estado["paciente_id"] == 7
    assert estado["paciente_cedula"] == "12345678"
    assert estado["paciente_nombre"] == "Ana Pérez"
    assert estado["contexto"]["controles"][0]["diagnostico"] == "Asma"
    assert estado["respuestas"] == {}
    assert estado["preguntas_hechas"] == []
    assert estado["siguiente_pregunta"] is None


def test_reiniciar_con_otro_paciente_limpia_identidad():
    estado = _estado()
    estado["paciente_id"] = 7
    estado["paciente_cedula"] = "12345678"

    cuestionario.reiniciar_estado(estado, "otro paciente, me duele el pecho")

    assert estado["dominio"] == "dolor_toracico"
    assert estado["paciente_id"] is None
    assert estado["paciente_cedula"] is None


def test_reiniciar_con_cedula_nueva_limpia_identidad():
    estado = _estado()
    estado["paciente_id"] = 7
    estado["paciente_cedula"] = "12345678"

    cuestionario.reiniciar_estado(
        estado, "me duele el pecho, cédula 87654321"
    )

    assert estado["paciente_id"] is None
    assert estado["paciente_cedula"] is None


def test_reiniciar_a_tema_desconocido_va_a_flujo_general():
    estado = _estado()
    estado["paciente_id"] = 7

    nuevo = cuestionario.reiniciar_estado(estado, "me duele la espalda")

    assert nuevo is None
    assert estado["dominio"] is None
    assert estado["motivo"] == "me duele la espalda"
    assert estado["paciente_id"] == 7
    assert estado["respuestas"] == {}
