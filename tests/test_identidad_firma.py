"""H-03/H-04: firma HMAC de identidad y roles en endpoints sensibles."""

import hashlib
import hmac
import time

import pytest
from fastapi import HTTPException
from starlette.requests import Request

import main


SECRETO = "secreto-de-prueba"


def _peticion(headers: dict[str, str]) -> Request:
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": [
                (clave.lower().encode("latin-1"), str(valor).encode("latin-1"))
                for clave, valor in headers.items()
            ],
        }
    )


def _firmar(usuario_id: str, rol: str, ts: str | None = None) -> dict[str, str]:
    ts = ts or str(int(time.time()))
    firma = hmac.new(
        SECRETO.encode("utf-8"),
        f"{usuario_id}|{rol}|{ts}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return {
        "X-Usuario-Id": usuario_id,
        "X-Usuario-Rol": rol,
        "X-Usuario-Nombre": "Prueba",
        "X-Usuario-Ts": ts,
        "X-Usuario-Firma": firma,
    }


@pytest.fixture(autouse=True)
def _config(monkeypatch):
    monkeypatch.setattr(main.settings, "IDENTITY_SECRET", SECRETO)
    monkeypatch.setattr(main.settings, "REQUIERE_FIRMA_IDENTIDAD", False)


def test_sin_firma_usa_headers():
    datos = main._datos_usuario(
        _peticion({"X-Usuario-Id": "5", "X-Usuario-Rol": "1"})
    )
    assert datos == {"id": "5", "rol": "1", "nombre": None}


def test_sin_firma_se_rechaza_si_es_obligatoria(monkeypatch):
    monkeypatch.setattr(main.settings, "REQUIERE_FIRMA_IDENTIDAD", True)
    with pytest.raises(HTTPException) as exc:
        main._datos_usuario(_peticion({"X-Usuario-Id": "5", "X-Usuario-Rol": "1"}))
    assert exc.value.status_code == 401


def test_rol_manipulado_invalida_la_firma():
    headers = _firmar("5", "1")
    headers["X-Usuario-Rol"] = "10"  # intento de escalada sin firmar
    with pytest.raises(HTTPException) as exc:
        main._datos_usuario(_peticion(headers))
    assert exc.value.status_code == 401


def test_firma_invalida_se_rechaza():
    headers = _firmar("5", "1")
    headers["X-Usuario-Firma"] = "0" * 64
    with pytest.raises(HTTPException) as exc:
        main._datos_usuario(_peticion(headers))
    assert exc.value.status_code == 401


def test_firma_expirada_se_rechaza():
    viejo = str(int(time.time()) - main.VENTANA_FIRMA_SEGUNDOS - 5)
    with pytest.raises(HTTPException) as exc:
        main._datos_usuario(_peticion(_firmar("5", "1", ts=viejo)))
    assert exc.value.status_code == 401


def test_rol_auditoria():
    assert main._exigir_rol(_peticion(_firmar("10", "10")), main.ROLES_AUDITORIA)["id"] == "10"
    with pytest.raises(HTTPException) as exc:
        main._exigir_rol(_peticion(_firmar("1", "1")), main.ROLES_AUDITORIA)
    assert exc.value.status_code == 403


def test_usuario_validacion_exige_firma():
    with pytest.raises(HTTPException) as exc:
        main._usuario_validacion(
            _peticion({"X-Usuario-Id": "10", "X-Usuario-Rol": "10"})
        )
    assert exc.value.status_code == 401


def test_usuario_validacion_rechaza_rol_no_autorizado():
    with pytest.raises(HTTPException) as exc:
        main._usuario_validacion(_peticion(_firmar("5", "1")))
    assert exc.value.status_code == 403


def test_usuario_validacion_acepta_superadmin_firmado():
    actor, rol = main._usuario_validacion(_peticion(_firmar("10", "10")))
    assert actor == "10"
    assert rol == "10"


def test_exigir_rol_exige_firma():
    with pytest.raises(HTTPException) as exc:
        main._exigir_rol(
            _peticion({"X-Usuario-Id": "10", "X-Usuario-Rol": "10"}),
            main.ROLES_AUDITORIA,
        )
    assert exc.value.status_code == 401
