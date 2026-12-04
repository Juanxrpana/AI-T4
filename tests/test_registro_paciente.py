"""Registro de paciente: no debe mezclarse con la orientación clínica."""

import asyncio

import pytest

import main


class _ProveedorFalso:
    def __init__(self, respuesta):
        self.respuesta = respuesta

    async def orientar(self, consulta, historial=None):
        return dict(self.respuesta)


def _respuesta_clinica():
    return {
        "tipo_respuesta": "orientacion",
        "mensaje": (
            "No hay un motivo de consulta registrado en esta conversación, solo "
            "datos de identificación del paciente."
        ),
        "especialidad_sugerida": "CONSULTA GENERAL",
        "especialidades_disponibles": [],
        "pregunta_aclaratoria": "¿Cuál es el teléfono del paciente?",
        "pregunta_activa": "¿Cuál es el teléfono del paciente?",
        "posibles_asociaciones": ["asociación"],
        "a_descartar": ["descarte"],
        "pruebas_sugeridas": ["prueba"],
        "recomendacion": "Agendar una valoración con CONSULTA GENERAL.",
        "observacion": "",
        "modulo_sugerido": "citas",
        "progreso": 40,
        "accion_sugerida": {
            "etiqueta": "Agendar CITA",
            "ruta": "/Citas/citasHoy",
            "visible": True,
        },
    }


@pytest.mark.parametrize(
    "texto",
    [
        "quiero registrar un paciente",
        "registrar paciente nuevo",
        "alta de paciente",
        "crear un paciente",
        "necesito agregar un paciente",
    ],
)
def test_pide_registro(texto):
    assert main._pide_registro(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "me duele la garganta",
        "agendar una cita para un paciente",
        "ver lista de pacientes",
        "cancelar registro",
    ],
)
def test_no_pide_registro(texto):
    assert not main._pide_registro(texto)


def test_cancela_registro():
    assert main._cancela_registro("cancelar registro")
    assert not main._cancela_registro("registrar un paciente")


def test_respuesta_registro_cancelado():
    respuesta = main._respuesta_registro_cancelado()

    assert respuesta["tipo_respuesta"] == "aclaracion"
    assert respuesta["progreso"] == 0
    assert respuesta["accion_sugerida"]["visible"] is False
    assert "Registro cancelado" in respuesta["mensaje"]


def test_limpiar_respuesta_registro():
    respuesta = _respuesta_clinica()
    main._limpiar_respuesta_registro(respuesta)

    assert respuesta["tipo_respuesta"] == "aclaracion"
    assert respuesta["especialidad_sugerida"] is None
    assert respuesta["posibles_asociaciones"] == []
    assert respuesta["a_descartar"] == []
    assert respuesta["pruebas_sugeridas"] == []
    assert respuesta["recomendacion"] == ""
    assert respuesta["modulo_sugerido"] is None
    assert respuesta["accion_sugerida"]["visible"] is False
    assert respuesta["progreso"] == 0
    # El mensaje y la pregunta del modelo se conservan.
    assert "motivo de consulta" in respuesta["mensaje"]
    assert respuesta["pregunta_aclaratoria"] == "¿Cuál es el teléfono del paciente?"


def test_flujo_registro_no_muestra_boton(monkeypatch):
    monkeypatch.setattr(main, "proveedor", _ProveedorFalso(_respuesta_clinica()))
    estado = {"registro_paciente": True}

    respuesta = asyncio.run(main._flujo_general("04141234567", [], estado))

    assert respuesta["tipo_respuesta"] == "aclaracion"
    assert respuesta["accion_sugerida"]["visible"] is False
    assert respuesta["progreso"] == 0
    assert respuesta["especialidad_sugerida"] is None
    assert respuesta["recomendacion"] == ""
    assert estado.get("completo") is not True


def test_flujo_registro_conserva_borrador(monkeypatch):
    borrador = {
        "nacionalidad": "V",
        "cedula": "12345678",
        "nombre": "Ana",
        "apellido": "Pérez",
        "telefono": "04141234567",
        "direccion": "Calle 1",
        "fn": "1990-05-10",
        "genero": "Femenino",
    }
    respuesta = _respuesta_clinica()
    respuesta.update(
        {
            "tipo_respuesta": "registro_paciente",
            "paciente_borrador": borrador,
            "accion_sugerida": {"etiqueta": "", "ruta": "", "visible": False},
        }
    )
    monkeypatch.setattr(main, "proveedor", _ProveedorFalso(respuesta))
    estado = {"registro_paciente": True}

    salida = asyncio.run(main._flujo_general("listo", [], estado))

    assert salida["tipo_respuesta"] == "registro_paciente"
    assert salida["paciente_borrador"] == borrador
    assert salida["accion_sugerida"]["visible"] is False
    assert estado.get("completo") is True
