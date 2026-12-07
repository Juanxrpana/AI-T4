"""Pruebas del medidor de latencia (sin depender del VPS)."""

import importlib.util
import sqlite3
from pathlib import Path

RUTA = Path(__file__).resolve().parents[1] / "scripts" / "medir_latencia.py"
_spec = importlib.util.spec_from_file_location("medir_latencia", RUTA)
medir = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(medir)


def test_percentil_vacio_y_unico():
    assert medir.percentil([], 95) is None
    assert medir.percentil([10], 95) == 10


def test_percentil_interpola():
    assert medir.percentil([10, 20], 50) == 15.0
    assert medir.percentil(list(range(1, 101)), 95) == 95.05


def test_resumen_basico():
    datos = medir.resumen([100, 200, 300, 400])
    assert datos["n"] == 4
    assert datos["min"] == 100
    assert datos["max"] == 400
    assert datos["p50"] == 250
    assert datos["media"] == 250


def _base(tmp_path):
    ruta = tmp_path / "latencia.db"
    con = sqlite3.connect(ruta)
    con.row_factory = sqlite3.Row
    con.execute(
        "CREATE TABLE auditoria ("
        "latencia_ms INTEGER, modelo_usado TEXT, resultado TEXT, ts TEXT)"
    )
    con.executemany(
        "INSERT INTO auditoria VALUES (?, ?, ?, ?)",
        [
            (100, "modelo-a", "ok", "2026-12-01T10:00:00+00:00"),
            (200, "modelo-a", "ok", "2026-12-01T11:00:00+00:00"),
            (300, "modelo-b", "degradado", "2026-12-02T09:00:00+00:00"),
            (None, "modelo-b", "ok", "2026-12-02T10:00:00+00:00"),
        ],
    )
    con.commit()
    return con


def test_cargar_filtra_por_fecha_y_nulos(tmp_path):
    con = _base(tmp_path)
    try:
        filas = medir.cargar(con, desde="2026-12-01", hasta="2026-12-01")
        assert len(filas) == 2
        assert all(fila["ts"].startswith("2026-12-01") for fila in filas)
        assert all(fila["latencia_ms"] is not None for fila in filas)
    finally:
        con.close()


def test_agrupar_y_por_dia(tmp_path):
    con = _base(tmp_path)
    try:
        filas = medir.cargar(con)
        por_modelo = medir.agrupar(filas, "modelo_usado")
        assert por_modelo["modelo-a"]["n"] == 2
        assert por_modelo["modelo-b"]["n"] == 1
        dias = medir.por_dia(filas)
        assert dias["2026-12-01"]["n"] == 2
        assert dias["2026-12-02"]["n"] == 1
    finally:
        con.close()


def test_markdown_incluye_global_y_dia(tmp_path):
    con = _base(tmp_path)
    try:
        filas = medir.cargar(con)
        texto = medir.construir_markdown(
            filas, "latencia.db", "2026-12-01", "2026-12-02", None
        )
        assert "# Latencia de /orientar" in texto
        assert "## Global" in texto
        assert "## Por día" in texto
        assert "| global | 3 |" in texto
        assert "2026-12-01" in texto
    finally:
        con.close()
