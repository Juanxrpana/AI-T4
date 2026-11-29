"""Bloqueo de alcance en /orientar y no avance del cuestionario."""

from fastapi.testclient import TestClient

import main

API_KEY = "test-api-key"


def _cliente(monkeypatch, llamadas):
    async def _precargar():
        return None

    async def _orientar(consulta, historial=None):
        llamadas.append(consulta)
        return {
            "tipo_respuesta": "orientacion",
            "mensaje": "Respuesta del modelo",
            "especialidad_sugerida": "Cardiología",
            "especialidades_disponibles": [],
            "pregunta_aclaratoria": "",
            "observacion": "",
            "accion_sugerida": {"etiqueta": "Ver", "ruta": "/", "visible": True},
        }

    async def _buscar(_q):
        return []

    monkeypatch.setattr(main.proveedor, "precargar_catalogo", _precargar)
    monkeypatch.setattr(main.proveedor, "orientar", _orientar)
    monkeypatch.setattr(main.php_client, "buscar_paciente", _buscar)
    return TestClient(main.app)


def _post(cliente, session_id, consulta):
    return cliente.post(
        "/orientar",
        json={"consulta": consulta, "session_id": session_id},
        headers={"X-API-Key": API_KEY},
    )


def test_fuera_de_alcance_no_llama_al_modelo(monkeypatch):
    llamadas = []
    with _cliente(monkeypatch, llamadas) as cliente:
        r = _post(cliente, "alcance-fib", "escribe el codigo fibonacci")

    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["tipo_respuesta"] == "aclaracion"
    assert "programación" in cuerpo["mensaje"] or "fuera del alcance" in cuerpo["mensaje"]
    assert cuerpo["progreso"] == 0
    assert llamadas == []


def test_saludo_no_inicia_cuestionario(monkeypatch):
    llamadas = []
    with _cliente(monkeypatch, llamadas) as cliente:
        r = _post(cliente, "alcance-hola", "hola")

    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["tipo_respuesta"] == "aclaracion"
    assert "motivo de consulta" in cuerpo["mensaje"].lower()
    assert cuerpo["progreso"] == 0
    assert llamadas == []


def test_fuera_de_alcance_corta_el_cuestionario(monkeypatch):
    llamadas = []
    with _cliente(monkeypatch, llamadas) as cliente:
        primera = _post(cliente, "alcance-flujo", "me duele el pecho")
        assert primera.status_code == 200
        assert primera.json()["pregunta_activa"]

        continuar = _post(cliente, "alcance-flujo", "continuar")
        assert continuar.status_code == 200
        assert continuar.json()["pregunta_activa"]

        fuera = _post(
            cliente, "alcance-flujo",
            "que plaga fue mas mortifera en la historia",
        )
        assert fuera.status_code == 200
        cuerpo = fuera.json()
        assert cuerpo["tipo_respuesta"] == "aclaracion"
        assert cuerpo["pregunta_activa"] == "¿Cuál es el motivo de consulta médica?"
        assert cuerpo["progreso"] == 0
        assert "cerró" in cuerpo["mensaje"]

        # El cuestionario anterior quedó cortado; un motivo médico inicia otro.
        nueva = _post(cliente, "alcance-flujo", "me duele el pecho")
        assert nueva.status_code == 200
        assert nueva.json()["pregunta_activa"]

    assert llamadas == []
