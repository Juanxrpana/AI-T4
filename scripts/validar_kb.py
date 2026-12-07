"""Valida la calidad y la procedencia de la base de conocimiento clínica.

Uso:
    python scripts/validar_kb.py --db storage/midi.db
    python scripts/validar_kb.py --db storage/midi.db --json
    python scripts/validar_kb.py --db storage/midi.db --estricto

Comprueba:
- dominios sin preguntas o sin palabras clave;
- duplicados normalizados por tabla y dominio;
- valores vacíos;
- huérfanos (FK y referencias lógicas);
- origen y curador de cada dominio.

Sale con código 1 si hay errores; con --estricto, también si hay advertencias.
No modifica la base.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

TABLAS_REQUERIDAS = (
    "dominio",
    "dominio_palabra_clave",
    "dominio_senal_alarma",
    "dominio_pregunta",
    "dominio_especialidad",
    "dominio_prueba",
    "dominio_asociacion",
    "dominio_descartar",
    "dominio_ejemplo",
)


def _existe(con: sqlite3.Connection, tabla: str) -> bool:
    fila = con.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (tabla,),
    ).fetchone()
    return bool(fila)


def _columnas(con: sqlite3.Connection, tabla: str) -> set[str]:
    return {fila[1] for fila in con.execute(f"PRAGMA table_info({tabla})")}


def _contar(con: sqlite3.Connection, sql: str, params=()) -> int:
    return int(con.execute(sql, params).fetchone()[0])


def _error(errores: list[dict], tipo: str, detalle: str) -> None:
    errores.append({"tipo": tipo, "detalle": detalle})


def _duplicados(
    con: sqlite3.Connection,
    errores: list[dict],
    tabla: str,
    columna: str,
    condicion: str = "1 = 1",
) -> None:
    sql = (
        f"SELECT dominio_id, {columna}, COUNT(*) AS n FROM {tabla} "
        f"WHERE {condicion} GROUP BY dominio_id, {columna} HAVING n > 1"
    )
    for dominio_id, valor, total in con.execute(sql):
        _error(
            errores,
            "duplicado",
            f"{tabla}.{columna}={valor!r} aparece {total} veces "
            f"en dominio_id={dominio_id}",
        )


def _vacios(
    con: sqlite3.Connection,
    errores: list[dict],
    tabla: str,
    columnas: tuple[str, ...],
    condicion: str = "1 = 1",
) -> None:
    for columna in columnas:
        sql = (
            f"SELECT id, dominio_id FROM {tabla} "
            f"WHERE ({columna} IS NULL OR TRIM({columna}) = '') "
            f"AND {condicion}"
        )
        for identificador, dominio_id in con.execute(sql):
            _error(
                errores,
                "vacio",
                f"{tabla}.{columna} vacío (id={identificador}, "
                f"dominio_id={dominio_id})",
            )


def _huerfanos(con: sqlite3.Connection, errores: list[dict]) -> None:
    for tabla, rowid, padre, fk in con.execute("PRAGMA foreign_key_check"):
        _error(
            errores,
            "huerfano",
            f"FK rota en {tabla} rowid={rowid} hacia {padre} (fk={fk})",
        )

    for tabla in TABLAS_REQUERIDAS[1:]:
        total = _contar(
            con,
            f"SELECT COUNT(*) FROM {tabla} c "
            "LEFT JOIN dominio d ON d.id = c.dominio_id "
            "WHERE d.id IS NULL",
        )
        if total:
            _error(errores, "huerfano", f"{tabla} tiene {total} filas sin dominio")

    for tabla in ("dominio_palabra_clave", "dominio_senal_alarma"):
        total = _contar(
            con,
            f"SELECT COUNT(*) FROM {tabla} a "
            f"LEFT JOIN {tabla} c ON c.id = a.alias_de "
            "WHERE a.alias_de IS NOT NULL AND c.id IS NULL",
        )
        if total:
            _error(errores, "huerfano", f"{tabla} tiene {total} alias sin canónico")

    if _existe(con, "kb_version_item"):
        total = _contar(
            con,
            "SELECT COUNT(*) FROM kb_version_item i "
            "LEFT JOIN kb_version v ON v.id = i.kb_version_id "
            "WHERE v.id IS NULL",
        )
        if total:
            _error(errores, "huerfano", f"kb_version_item tiene {total} filas sin versión")

    if _existe(con, "dominio_aprendido"):
        total = _contar(
            con,
            "SELECT COUNT(*) FROM dominio_aprendido a "
            "LEFT JOIN dominio d ON d.id = a.dominio_id "
            "WHERE d.id IS NULL",
        )
        if total:
            _error(errores, "huerfano", f"dominio_aprendido tiene {total} filas sin dominio")


def validar(db_path: str | Path) -> dict:
    ruta = Path(db_path)
    errores: list[dict] = []
    advertencias: list[dict] = []
    dominios: list[dict] = []

    if not ruta.exists():
        return {
            "ok": False,
            "errores": [{"tipo": "db", "detalle": f"No existe {ruta}"}],
            "advertencias": [],
            "dominios": [],
        }

    con = sqlite3.connect(str(ruta))
    con.row_factory = sqlite3.Row
    try:
        faltan = [tabla for tabla in TABLAS_REQUERIDAS if not _existe(con, tabla)]
        if faltan:
            _error(
                errores,
                "esquema",
                "Faltan tablas: " + ", ".join(faltan),
            )
            return {
                "ok": False,
                "errores": errores,
                "advertencias": advertencias,
                "dominios": dominios,
            }

        columnas = _columnas(con, "dominio")
        if "origen" not in columnas:
            _error(errores, "esquema", "Falta dominio.origen; ejecuta migraciones")
        if "curador" not in columnas:
            _error(errores, "esquema", "Falta dominio.curador; ejecuta migraciones")

        origen_expr = "d.origen" if "origen" in columnas else "NULL"
        curador_expr = "d.curador" if "curador" in columnas else "NULL"
        filas = con.execute(
            "SELECT d.id, d.clave, d.nombre, d.activo, "
            f"{origen_expr} AS origen, {curador_expr} AS curador, d.confianza, "
            "(SELECT COUNT(*) FROM dominio_pregunta p WHERE p.dominio_id = d.id "
            " AND p.activo = 1 AND p.estado = 'aprobado') AS preguntas, "
            "(SELECT COUNT(*) FROM dominio_palabra_clave p WHERE p.dominio_id = d.id "
            " AND p.activo = 1 AND p.estado = 'aprobado' AND p.alias_de IS NULL) "
            "AS palabras, "
            "(SELECT COUNT(*) FROM dominio_senal_alarma s WHERE s.dominio_id = d.id "
            " AND s.activo = 1 AND s.estado = 'aprobado' AND s.alias_de IS NULL) "
            "AS senales "
            "FROM dominio d ORDER BY d.clave"
        ).fetchall()

        for fila in filas:
            dominio = dict(fila)
            dominios.append(dominio)
            clave = str(dominio["clave"] or "").strip()
            nombre = str(dominio["nombre"] or "").strip()
            origen = str(dominio["origen"] or "").strip()
            curador = str(dominio["curador"] or "").strip()
            activo = bool(dominio["activo"])

            if not clave or not nombre:
                _error(errores, "vacio", f"dominio id={dominio['id']} sin clave/nombre")
            if origen not in {"seed", "aprendido", "propuesta"}:
                _error(
                    errores,
                    "procedencia",
                    f"{clave}: origen inválido {origen!r}",
                )
            if not curador:
                _error(
                    errores,
                    "procedencia",
                    f"{clave}: curador vacío",
                )
            if activo and dominio["preguntas"] == 0:
                _error(errores, "sin_preguntas", f"{clave}: sin preguntas aprobadas")
            if activo and dominio["palabras"] == 0:
                _error(errores, "sin_palabras", f"{clave}: sin palabras clave")
            if activo and dominio["senales"] == 0:
                advertencias.append({
                    "tipo": "sin_senales",
                    "detalle": f"{clave}: sin señales de alarma",
                })
            if origen == "aprendido" and _existe(con, "dominio_aprendido"):
                total = _contar(
                    con,
                    "SELECT COUNT(*) FROM dominio_aprendido WHERE dominio_id = ?",
                    (dominio["id"],),
                )
                if not total:
                    advertencias.append({
                        "tipo": "procedencia",
                        "detalle": f"{clave}: dominio aprendido sin fila de auditoría",
                    })

        _duplicados(
            con, errores, "dominio_palabra_clave", "valor_normalizado",
            "activo = 1 AND alias_de IS NULL",
        )
        _duplicados(
            con, errores, "dominio_palabra_clave", "valor_normalizado",
            "activo = 1 AND alias_de IS NOT NULL",
        )
        _duplicados(
            con, errores, "dominio_senal_alarma", "valor_normalizado",
            "activo = 1 AND alias_de IS NULL",
        )
        _duplicados(
            con, errores, "dominio_senal_alarma", "valor_normalizado",
            "activo = 1 AND alias_de IS NOT NULL",
        )
        _duplicados(con, errores, "dominio_pregunta", "clave", "activo = 1")
        _duplicados(con, errores, "dominio_especialidad", "nombre_normalizado", "activo = 1")
        _duplicados(con, errores, "dominio_prueba", "nombre_normalizado", "activo = 1")
        _duplicados(con, errores, "dominio_asociacion", "valor_normalizado", "activo = 1")
        _duplicados(con, errores, "dominio_descartar", "valor_normalizado", "activo = 1")
        _duplicados(con, errores, "dominio_ejemplo", "texto_normalizado", "activo = 1")

        _vacios(con, errores, "dominio_palabra_clave", ("valor", "valor_normalizado"))
        _vacios(con, errores, "dominio_senal_alarma", ("valor", "valor_normalizado"))
        _vacios(con, errores, "dominio_pregunta", ("clave", "texto"))
        _vacios(con, errores, "dominio_especialidad", ("nombre", "nombre_normalizado"))
        _vacios(con, errores, "dominio_prueba", ("nombre", "nombre_normalizado"))
        _vacios(con, errores, "dominio_asociacion", ("valor", "valor_normalizado"))
        _vacios(con, errores, "dominio_descartar", ("valor", "valor_normalizado"))
        _vacios(con, errores, "dominio_ejemplo", ("texto", "texto_normalizado"))

        _huerfanos(con, errores)

        return {
            "ok": not errores,
            "errores": errores,
            "advertencias": advertencias,
            "dominios": dominios,
        }
    finally:
        con.close()


def _markdown(resultado: dict) -> str:
    lineas = [
        "# Validación de la KB",
        "",
        "## Resumen",
        "",
        f"- Dominios: {len(resultado['dominios'])}",
        f"- Errores: {len(resultado['errores'])}",
        f"- Advertencias: {len(resultado['advertencias'])}",
        "",
        "## Procedencia",
        "",
        "| Clave | Nombre | Activo | Origen | Curador | Confianza | Preguntas | Palabras | Señales |",
        "|---|---|---:|---|---|---:|---:|---:|---:|",
    ]
    for dominio in resultado["dominios"]:
        confianza = dominio.get("confianza")
        confianza_texto = "-" if confianza is None else f"{float(confianza):.2f}"
        lineas.append(
            f"| {dominio['clave']} | {dominio['nombre']} | "
            f"{'sí' if dominio['activo'] else 'no'} | "
            f"{dominio.get('origen') or '-'} | {dominio.get('curador') or '-'} | "
            f"{confianza_texto} | {dominio['preguntas']} | "
            f"{dominio['palabras']} | {dominio['senales']} |"
        )
    lineas.extend(["", "## Errores", ""])
    if resultado["errores"]:
        lineas.extend(
            f"- [{e['tipo']}] {e['detalle']}" for e in resultado["errores"]
        )
    else:
        lineas.append("- Sin errores.")
    lineas.extend(["", "## Advertencias", ""])
    if resultado["advertencias"]:
        lineas.extend(
            f"- [{a['tipo']}] {a['detalle']}"
            for a in resultado["advertencias"]
        )
    else:
        lineas.append("- Sin advertencias.")
    return "\n".join(lineas)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Valida la KB clínica en SQLite")
    parser.add_argument("--db", default="storage/midi.db")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--salida", default=None)
    parser.add_argument("--estricto", action="store_true")
    args = parser.parse_args(argv)

    resultado = validar(args.db)
    if args.json:
        texto = json.dumps(resultado, ensure_ascii=False, indent=2)
    else:
        texto = _markdown(resultado)

    if args.salida:
        Path(args.salida).write_text(texto + "\n", encoding="utf-8")
    else:
        print(texto)

    if resultado["errores"]:
        return 1
    if args.estricto and resultado["advertencias"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
