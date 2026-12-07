#!/usr/bin/env python3
"""Mide la latencia extremo a extremo de POST /orientar.

Fuente: `auditoria.latencia_ms`, escrita por `main.py` al cerrar cada turno
(desde el inicio del handler hasta antes de persistir). No mide solo el
detector: incluye cuestionario, proveedor y saneado.

Uso:
    venv/bin/python3 scripts/medir_latencia.py
    venv/bin/python3 scripts/medir_latencia.py --desde 2026-12-01 --hasta 2026-12-07
    venv/bin/python3 scripts/medir_latencia.py --json
    venv/bin/python3 scripts/medir_latencia.py --salida docs/evaluacion/latencia.md

Si no hay filas, sale con codigo 1 y no inventa datos.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path


def percentil(valores: list[float], p: float) -> float | None:
    """Percentil por interpolacion lineal. Devuelve None si no hay datos."""
    if not valores:
        return None
    datos = sorted(float(v) for v in valores)
    if len(datos) == 1:
        return datos[0]
    k = (len(datos) - 1) * (p / 100.0)
    inferior = int(k)
    superior = min(inferior + 1, len(datos) - 1)
    if inferior == superior:
        return datos[inferior]
    return datos[inferior] + (datos[superior] - datos[inferior]) * (k - inferior)


def resumen(valores: list[float]) -> dict:
    """Resumen estadistico de una lista de latencias en milisegundos."""
    if not valores:
        return {"n": 0}
    return {
        "n": len(valores),
        "min": round(min(valores), 2),
        "p50": round(percentil(valores, 50) or 0.0, 2),
        "p90": round(percentil(valores, 90) or 0.0, 2),
        "p95": round(percentil(valores, 95) or 0.0, 2),
        "p99": round(percentil(valores, 99) or 0.0, 2),
        "media": round(statistics.fmean(valores), 2),
        "max": round(max(valores), 2),
    }


def _tabla_existe(con: sqlite3.Connection) -> bool:
    fila = con.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='auditoria'"
    ).fetchone()
    return fila is not None


def cargar(
    con: sqlite3.Connection,
    desde: str | None = None,
    hasta: str | None = None,
    modelo: str | None = None,
) -> list[dict]:
    """Lee los turnos con latencia registrada."""
    sql = (
        "SELECT latencia_ms, modelo_usado, resultado, ts "
        "FROM auditoria WHERE latencia_ms IS NOT NULL"
    )
    parametros: list[str] = []
    if desde:
        sql += " AND substr(ts, 1, 10) >= ?"
        parametros.append(desde)
    if hasta:
        sql += " AND substr(ts, 1, 10) <= ?"
        parametros.append(hasta)
    if modelo:
        sql += " AND COALESCE(modelo_usado, '') = ?"
        parametros.append(modelo)
    sql += " ORDER BY ts"
    return [dict(fila) for fila in con.execute(sql, parametros).fetchall()]


def agrupar(filas: list[dict], clave: str) -> dict[str, dict]:
    """Agrupa por una columna y resume `latencia_ms` en cada grupo."""
    grupos: dict[str, list[float]] = {}
    for fila in filas:
        valor = str(fila.get(clave) or "(sin dato)")
        grupos.setdefault(valor, []).append(float(fila["latencia_ms"]))
    return {nombre: resumen(valores) for nombre, valores in sorted(grupos.items())}


def por_dia(filas: list[dict]) -> dict[str, dict]:
    """Agrupa por fecha ISO (YYYY-MM-DD) del campo `ts`."""
    grupos: dict[str, list[float]] = {}
    for fila in filas:
        dia = str(fila.get("ts") or "")[:10] or "(sin fecha)"
        grupos.setdefault(dia, []).append(float(fila["latencia_ms"]))
    return {dia: resumen(valores) for dia, valores in sorted(grupos.items())}


def _fila_md(nombre: str, datos: dict) -> str:
    if not datos or not datos.get("n"):
        return f"| {nombre} | 0 | - | - | - | - | - | - | - |"
    return (
        f"| {nombre} | {datos['n']} | {datos['min']:.2f} | {datos['p50']:.2f} "
        f"| {datos['p90']:.2f} | {datos['p95']:.2f} | {datos['p99']:.2f} "
        f"| {datos['media']:.2f} | {datos['max']:.2f} |"
    )


def construir_markdown(
    filas: list[dict],
    base: str,
    desde: str | None,
    hasta: str | None,
    modelo: str | None,
) -> str:
    ventana = []
    if desde:
        ventana.append(f"desde {desde}")
    if hasta:
        ventana.append(f"hasta {hasta}")
    if modelo:
        ventana.append(f"modelo {modelo}")
    filtro = ", ".join(ventana) if ventana else "sin filtro"

    lineas = [
        "# Latencia de /orientar",
        "",
        f"- **Generado:** {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        f"- **Base:** `{base}`",
        f"- **Filtro:** {filtro}",
        f"- **Turnos con latencia:** {len(filas)}",
        "- **Fuente:** `auditoria.latencia_ms` (extremo a extremo, no solo el detector)",
        "",
        "## Global",
        "",
        "| Grupo | n | min | p50 | p90 | p95 | p99 | media | max |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        _fila_md("global", resumen([float(f["latencia_ms"]) for f in filas])),
        "",
        "## Por modelo",
        "",
        "| Modelo | n | min | p50 | p90 | p95 | p99 | media | max |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for nombre, datos in agrupar(filas, "modelo_usado").items():
        lineas.append(_fila_md(nombre, datos))

    lineas += [
        "",
        "## Por resultado",
        "",
        "| Resultado | n | min | p50 | p90 | p95 | p99 | media | max |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for nombre, datos in agrupar(filas, "resultado").items():
        lineas.append(_fila_md(nombre, datos))

    lineas += [
        "",
        "## Por día",
        "",
        "| Día | n | min | p50 | p90 | p95 | p99 | media | max |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for nombre, datos in por_dia(filas).items():
        lineas.append(_fila_md(nombre, datos))

    lineas.append("")
    return "\n".join(lineas)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Mide la latencia real de /orientar desde la tabla auditoria."
    )
    parser.add_argument("--db", default="storage/midi.db", help="Ruta a SQLite")
    parser.add_argument("--desde", help="Fecha ISO inicial (YYYY-MM-DD)")
    parser.add_argument("--hasta", help="Fecha ISO final (YYYY-MM-DD)")
    parser.add_argument("--modelo", help="Filtra por modelo_usado")
    parser.add_argument("--json", action="store_true", help="Salida JSON")
    parser.add_argument("--salida", help="Escribe el Markdown en esta ruta")
    args = parser.parse_args(argv)

    ruta = Path(args.db)
    if not ruta.exists():
        print(f"No existe la base: {ruta}", file=sys.stderr)
        return 1

    con = sqlite3.connect(str(ruta))
    con.row_factory = sqlite3.Row
    try:
        if not _tabla_existe(con):
            print("La base no tiene tabla auditoria", file=sys.stderr)
            return 1
        filas = cargar(con, args.desde, args.hasta, args.modelo)
    finally:
        con.close()

    if not filas:
        print(
            "No hay turnos con latencia registrada. "
            "Genera trafico en /orientar y vuelve a ejecutar.",
            file=sys.stderr,
        )
        return 1

    if args.json:
        datos = {
            "global": resumen([float(f["latencia_ms"]) for f in filas]),
            "por_modelo": agrupar(filas, "modelo_usado"),
            "por_resultado": agrupar(filas, "resultado"),
            "por_dia": por_dia(filas),
        }
        print(json.dumps(datos, ensure_ascii=False, indent=2))
        return 0

    markdown = construir_markdown(filas, args.db, args.desde, args.hasta, args.modelo)
    if args.salida:
        destino = Path(args.salida)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(markdown, encoding="utf-8")
        print(f"Escrito: {destino}")
    else:
        print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
