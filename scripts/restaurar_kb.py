"""Restaura solo las tablas de la KB desde un backup SQLite.

Uso:
    # 1. Detén el servicio para evitar escrituras
    supervisorctl stop chatbotfastapi:chatbotfastapi_00

    # 2. Restaura
    venv/bin/python3 scripts/restaurar_kb.py --desde /tmp/midi-backup.db

    # 2b. O solo añade los dominios que falten, sin borrar la KB actual
    venv/bin/python3 scripts/restaurar_kb.py --desde /tmp/midi-backup.db --fusionar

    # 3. Arranca
    supervisorctl start chatbotfastapi:chatbotfastapi_00

El script:
- Copia el respaldo actual a storage/midi.db.antes-<fecha>.
- Sin --fusionar: reemplaza dominio*, kb_version*, dominio_aprendido y config_aprendizaje.
- Con --fusionar: conserva la KB actual y añade los dominios del backup que falten.
- No toca sesiones, mensajes, consultas, turnos, evidencia ni auditoría.
- Repara claves foráneas que apunten a filas que no estén en la base actual.
"""

import argparse
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path


# Orden de borrado: hijas primero.
BORRADO = [
    "dominio_aprendido",
    "kb_version_item",
    "dominio_ejemplo",
    "dominio_descartar",
    "dominio_asociacion",
    "dominio_prueba",
    "dominio_especialidad",
    "dominio_pregunta",
    "dominio_senal_alarma",
    "dominio_palabra_clave",
    "dominio",
    "kb_version",
    "config_aprendizaje",
]

# Orden de inserción: padres primero.
INSERCION = [
    "dominio",
    "dominio_pregunta",
    "dominio_palabra_clave",
    "dominio_senal_alarma",
    "dominio_especialidad",
    "dominio_prueba",
    "dominio_asociacion",
    "dominio_descartar",
    "dominio_ejemplo",
    "kb_version",
    "kb_version_item",
    "dominio_aprendido",
    "config_aprendizaje",
]


def _columnas(con: sqlite3.Connection, tabla: str, esquema: str = "") -> list[str]:
    prefijo = f"{esquema}." if esquema else ""
    cur = con.execute(f"SELECT * FROM {prefijo}{tabla} LIMIT 0")
    return [d[0] for d in cur.description]


def _existe(con: sqlite3.Connection, tabla: str, esquema: str = "") -> bool:
    prefijo = f"{esquema}." if esquema else ""
    cur = con.execute(
        f"SELECT 1 FROM {prefijo}sqlite_master WHERE type='table' AND name=?",
        (tabla,),
    )
    return cur.fetchone() is not None


# Hijas de dominio que se remapean al fusionar.
TABLAS_HIJAS = [
    "dominio_pregunta",
    "dominio_palabra_clave",
    "dominio_senal_alarma",
    "dominio_especialidad",
    "dominio_prueba",
    "dominio_asociacion",
    "dominio_descartar",
    "dominio_ejemplo",
    "dominio_aprendido",
]


def _fusionar(con: sqlite3.Connection, origen: str, solo_claves: list[str]) -> None:
    """Añade al destino los dominios que falten, sin borrar lo existente.

    Conserva la KB actual y recupera del backup los dominios aprendidos (o los
    que se indiquen con --clave). Remapea los ids de las tablas hijas.
    """
    con.execute("ATTACH DATABASE ? AS bk", (origen,))
    try:
        if solo_claves:
            marcas = ",".join("?" for _ in solo_claves)
            filas = con.execute(
                f"SELECT clave, id FROM bk.dominio WHERE clave IN ({marcas})",
                solo_claves,
            ).fetchall()
        else:
            filas = con.execute(
                "SELECT clave, id FROM bk.dominio "
                "WHERE clave NOT IN (SELECT clave FROM main.dominio)"
            ).fetchall()

        if not filas:
            print("No hay dominios nuevos que fusionar")
            return

        cols_dominio = [
            c
            for c in _columnas(con, "dominio", "bk")
            if c in _columnas(con, "dominio") and c != "id"
        ]
        lista_dominio = ",".join(cols_dominio)
        marcas_dominio = ",".join("?" for _ in cols_dominio)

        for clave, viejo_id in filas:
            if con.execute(
                "SELECT 1 FROM main.dominio WHERE clave = ?", (clave,)
            ).fetchone():
                print(f"Saltado (ya existe): {clave}")
                continue

            datos = con.execute(
                f"SELECT {lista_dominio} FROM bk.dominio WHERE id = ?",
                (viejo_id,),
            ).fetchone()
            cur = con.execute(
                f"INSERT INTO main.dominio ({lista_dominio}) "
                f"VALUES ({marcas_dominio})",
                datos,
            )
            nuevo_id = cur.lastrowid
            print(f"Añadido: {clave} (id {nuevo_id})")

            for tabla in TABLAS_HIJAS:
                if not _existe(con, tabla, "bk") or not _existe(con, tabla):
                    continue
                cols = [
                    c
                    for c in _columnas(con, tabla, "bk")
                    if c in _columnas(con, tabla) and c != "id"
                ]
                if "dominio_id" not in cols:
                    continue
                hijos = con.execute(
                    f"SELECT {','.join(cols)} FROM bk.{tabla} "
                    "WHERE dominio_id = ?",
                    (viejo_id,),
                ).fetchall()
                if not hijos:
                    continue
                pos = cols.index("dominio_id")
                hijos = [
                    tuple(nuevo_id if i == pos else v for i, v in enumerate(fila))
                    for fila in hijos
                ]
                marcas = ",".join("?" for _ in cols)
                con.executemany(
                    f"INSERT INTO main.{tabla} ({','.join(cols)}) "
                    f"VALUES ({marcas})",
                    hijos,
                )
                print(f"  {tabla}: {len(hijos)} filas")
    finally:
        try:
            con.execute("DETACH DATABASE bk")
        except sqlite3.Error:
            pass


def _reparar_fk(con: sqlite3.Connection) -> list[tuple]:
    reparadas = []
    for tabla, rowid, padre, _fkid in con.execute("PRAGMA foreign_key_check"):
        if tabla == "dominio_aprendido":
            con.execute(
                "UPDATE dominio_aprendido SET consulta_id=NULL, "
                "evidencia_turno_id=NULL WHERE id=?",
                (rowid,),
            )
        elif tabla == "consulta":
            con.execute(
                "UPDATE consulta SET dominio_id=NULL WHERE id=?", (rowid,)
            )
        elif tabla == "evidencia_turno":
            con.execute(
                "UPDATE evidencia_turno SET kb_version_id=NULL WHERE id=?", (rowid,)
            )
        else:
            reparadas.append((tabla, rowid, padre))
    return reparadas


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Restaura solo la KB desde un backup SQLite."
    )
    parser.add_argument("--desde", required=True, help="Backup .db sin comprimir")
    parser.add_argument(
        "--destino",
        default="storage/midi.db",
        help="Base activa (default: storage/midi.db)",
    )
    parser.add_argument(
        "--fusionar",
        action="store_true",
        help="Solo añade dominios que falten; no borra la KB actual",
    )
    parser.add_argument(
        "--clave",
        action="append",
        default=[],
        help="Con --fusionar, limita a esta clave (se puede repetir)",
    )
    args = parser.parse_args()

    origen = Path(args.desde)
    destino = Path(args.destino)
    if not origen.exists():
        raise SystemExit(f"No existe el backup: {origen}")
    if not destino.exists():
        raise SystemExit(f"No existe la base activa: {destino}")

    chk = sqlite3.connect(str(origen))
    try:
        revisar = chk.execute("PRAGMA integrity_check").fetchone()[0]
        if revisar != "ok":
            raise SystemExit(f"El backup no pasa integrity_check: {revisar}")
        if not _existe(chk, "dominio"):
            raise SystemExit("El backup no tiene la tabla dominio")
    finally:
        chk.close()

    copia = destino.with_name(
        f"{destino.name}.antes-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    )
    shutil.copy2(destino, copia)
    print(f"Respaldo de la base actual: {copia}")

    con = sqlite3.connect(str(destino))
    try:
        con.execute("PRAGMA foreign_keys=OFF")
        con.execute("BEGIN")
        if args.fusionar:
            _fusionar(con, str(origen), args.clave)
        else:
            con.execute("ATTACH DATABASE ? AS bk", (str(origen),))
            for tabla in BORRADO:
                if _existe(con, tabla) and _existe(con, tabla, "bk"):
                    con.execute(f"DELETE FROM {tabla}")
                elif _existe(con, tabla):
                    print(
                        f"Aviso: el backup no tiene {tabla}; "
                        "se conservan las filas actuales"
                    )

            for tabla in INSERCION:
                if not _existe(con, tabla, "bk") or not _existe(con, tabla):
                    continue
                cols_destino = _columnas(con, tabla)
                cols_origen = _columnas(con, tabla, "bk")
                cols = [c for c in cols_destino if c in cols_origen]
                if not cols:
                    continue
                lista = ",".join(cols)
                marcas = ",".join("?" for _ in cols)
                filas = con.execute(
                    f"SELECT {lista} FROM bk.{tabla}"
                ).fetchall()
                con.executemany(
                    f"INSERT INTO {tabla} ({lista}) VALUES ({marcas})",
                    filas,
                )
                print(f"{tabla}: {len(filas)} filas")
            con.execute("DETACH DATABASE bk")

        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.execute("PRAGMA foreign_keys=ON")
        pendientes = _reparar_fk(con)
        con.commit()
        con.close()

    if pendientes:
        print("Claves foráneas pendientes (revisar):", pendientes)
    else:
        print("Claves foráneas: OK")

    con = sqlite3.connect(str(destino))
    try:
        dominios = con.execute(
            "SELECT clave, nombre, origen FROM dominio ORDER BY id"
        ).fetchall()
        print(f"Dominios en la base: {len(dominios)}")
        for clave, nombre, origen in dominios:
            print(f"  - {clave}: {nombre} ({origen})")
    finally:
        con.close()


if __name__ == "__main__":
    main()
