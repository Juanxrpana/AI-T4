"""Listado de dominios clínicos disponibles desde el chat."""

import pytest

import main
from ai import comun
from ai.guard import sanitizar_respuesta
from ai.schemas import RespuestaOrientacion


@pytest.mark.parametrize(
    "texto",
    [
        "¿qué dominios hay?",
        "lista de dominios",
        "¿qué enfermedades atiende?",
        "¿qué temas maneja?",
        "¿qué síntomas orienta?",
        "muéstrame los dominios disponibles",
    ],
)
def test_pide_dominios(texto):
    assert main._pide_dominios(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "me duele la garganta",
        "¿qué especialidades hay?",
        "¿qué enfermedades tiene el paciente?",
        "agendar una cita",
        "dolor abdominal desde ayer",
    ],
)
def test_no_pide_dominios(texto):
    assert not main._pide_dominios(texto)


def test_respuesta_dominios_lista_la_kb_activa():
    respuesta = main._respuesta_dominios()

    assert respuesta["tipo_respuesta"] == "dominios"
    assert respuesta["accion_sugerida"]["visible"] is False
    assert respuesta["progreso"] == 0
    assert respuesta["especialidades_disponibles"] == []

    nombres = respuesta["dominios_disponibles"]
    assert len(nombres) >= 4
    assert "Fiebre" in nombres
    assert "Dolor torácico" in nombres


def test_guard_conserva_los_dominios_y_los_sanea():
    limpia = sanitizar_respuesta(
        {
            "tipo_respuesta": "dominios",
            "mensaje": "Estos son los dominios clínicos:",
            "dominios_disponibles": ["Fiebre", "<b>Dolor</b> torácico"],
        }
    )

    assert limpia["tipo_respuesta"] == "dominios"
    assert "Fiebre" in limpia["dominios_disponibles"]
    assert all("<b>" not in d for d in limpia["dominios_disponibles"])


def test_validar_respuesta_limpia_especialidad_en_dominios():
    r = RespuestaOrientacion(
        tipo_respuesta="dominios",
        mensaje="Estos son los dominios.",
        especialidad_sugerida="Cardiología",
    )

    limpia = comun.validar_respuesta(r)

    assert limpia.especialidad_sugerida is None
