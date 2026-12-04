"""Alta idempotente de los dominios extra de la KB."""

import asyncio
import sqlite3

import pytest

from scripts import agregar_dominios
from storage import conocimiento, db


@pytest.fixture()
def base_extra(tmp_path, monkeypatch):
    ruta = tmp_path / "extra.db"
    monkeypatch.setattr(db, "DB_PATH", ruta)
    conocimiento.invalidar_cache()
    yield ruta
    conocimiento.invalidar_cache()


def _con(ruta):
    con = sqlite3.connect(str(ruta))
    con.row_factory = sqlite3.Row
    return con


def test_agrega_dominios_extra(base_extra):
    asyncio.run(agregar_dominios.main())
    conocimiento.invalidar_cache()

    con = _con(base_extra)
    try:
        claves = {fila["clave"] for fila in con.execute("SELECT clave FROM dominio")}
        assert {"dolor_garganta", "lumbalgia", "migrana"} <= claves
        assert con.execute("SELECT COUNT(*) FROM dominio").fetchone()[0] == 7
        assert con.execute("SELECT COUNT(*) FROM dominio_pregunta").fetchone()[0] == 34
        assert (
            con.execute(
                "SELECT COUNT(*) FROM dominio_palabra_clave "
                "WHERE dominio_id = (SELECT id FROM dominio WHERE clave = 'lesion_piel') "
                "AND valor_normalizado = 'piel'"
            ).fetchone()[0]
            == 1
        )
    finally:
        con.close()

    snapshot = conocimiento.snapshot_sincrono(recargar=True)
    assert "dolor_garganta" in snapshot
    assert snapshot["dolor_garganta"]["preguntas"]
    assert snapshot["lumbalgia"]["especialidades"][0] == "TRAUMATOLOGIA"


def test_segunda_ejecucion_es_idempotente(base_extra):
    asyncio.run(agregar_dominios.main())
    asyncio.run(agregar_dominios.main())
    conocimiento.invalidar_cache()

    con = _con(base_extra)
    try:
        assert con.execute("SELECT COUNT(*) FROM dominio").fetchone()[0] == 7
        assert con.execute("SELECT COUNT(*) FROM dominio_pregunta").fetchone()[0] == 34
        assert (
            con.execute(
                "SELECT COUNT(*) FROM dominio_palabra_clave "
                "WHERE valor_normalizado = 'piel'"
            ).fetchone()[0]
            == 1
        )
    finally:
        con.close()
