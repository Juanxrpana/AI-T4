"""Validador de calidad y procedencia de la KB."""

import asyncio
import sqlite3

from scripts import agregar_dominios, validar_kb
from storage import conocimiento, db


def _kb(tmp_path, monkeypatch):
    ruta = tmp_path / "kb_validar.db"
    monkeypatch.setattr(db, "DB_PATH", ruta)
    conocimiento.invalidar_cache()
    asyncio.run(db.init_db())
    asyncio.run(agregar_dominios.main())
    conocimiento.invalidar_cache()
    return ruta


def test_kb_sembrada_sin_errores(tmp_path, monkeypatch):
    ruta = _kb(tmp_path, monkeypatch)
    resultado = validar_kb.validar(ruta)

    assert resultado["errores"] == []
    assert resultado["dominios"]
    assert all(dominio["curador"] for dominio in resultado["dominios"])
    assert all(
        dominio["origen"] in {"seed", "aprendido", "propuesta"}
        for dominio in resultado["dominios"]
    )


def test_detecta_dominio_incompleto(tmp_path, monkeypatch):
    ruta = _kb(tmp_path, monkeypatch)

    con = sqlite3.connect(ruta)
    try:
        con.execute(
            "INSERT INTO dominio "
            "(clave, nombre, min_preguntas, max_preguntas, activo, "
            " creado_en, actualizado_en, origen, confianza, curador) "
            "VALUES ('incompleto', '', 3, 5, 1, ?, ?, 'seed', NULL, NULL)",
            ("2026-12-07T00:00:00", "2026-12-07T00:00:00"),
        )
        dominio_id = con.execute(
            "SELECT id FROM dominio WHERE clave = 'incompleto'"
        ).fetchone()[0]
        con.execute(
            "INSERT INTO dominio_palabra_clave "
            "(dominio_id, valor, valor_normalizado, origen, activo, "
            " estado, alias_de, creado_en) "
            "VALUES (?, '', '', 'seed', 1, 'aprobado', NULL, ?)",
            (dominio_id, "2026-12-07T00:00:00"),
        )
        con.commit()
    finally:
        con.close()

    resultado = validar_kb.validar(ruta)
    tipos = {error["tipo"] for error in resultado["errores"]}
    assert "sin_preguntas" in tipos
    assert "vacio" in tipos
    assert "procedencia" in tipos
