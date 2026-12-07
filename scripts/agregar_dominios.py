"""Agrega dominios extra de la KB si no existen. Es idempotente.

Uso:
    venv/bin/python3 scripts/agregar_dominios.py

Lee `knowledge/dominios_extra.json`, inserta los dominios que falten con
`origen = 'seed'` y publica una nueva `kb_version`. No modifica los dominios
existentes ni los aprendidos.
"""

import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ai.evidencia import normalizar  # noqa: E402
from storage import conocimiento, db  # noqa: E402

RUTA = Path("knowledge/dominios_extra.json")
RUTA_PALABRAS = Path("knowledge/palabras_extra.json")


def _ahora() -> str:
    return datetime.now(timezone.utc).isoformat()


def _separar(valores: list[str]) -> tuple[list[tuple[str, str]], list[tuple[str, str, str]]]:
    canonicos: list[tuple[str, str]] = []
    alias: list[tuple[str, str, str]] = []
    vistos: dict[str, str] = {}
    for valor in valores or []:
        texto = (valor or "").strip()
        norm = normalizar(texto)
        if not norm:
            continue
        if norm in vistos:
            alias.append((texto, norm, vistos[norm]))
        else:
            vistos[norm] = texto
            canonicos.append((texto, norm))
    return canonicos, alias


async def _insertar_dominio(con, clave: str, cfg: dict, ahora: str) -> int:
    cur = await con.execute(
        "INSERT INTO dominio "
        "(clave, nombre, min_preguntas, max_preguntas, activo, "
        " creado_en, actualizado_en, origen, confianza, curador) "
        "VALUES (?, ?, ?, ?, 1, ?, ?, 'seed', NULL, 'Equipo MIDI')",
        (
            clave,
            cfg.get("nombre", clave),
            int(cfg.get("min_preguntas", 3)),
            int(cfg.get("max_preguntas", 5)),
            ahora,
            ahora,
        ),
    )
    dominio_id = int(cur.lastrowid)

    for tabla in ("dominio_palabra_clave", "dominio_senal_alarma"):
        campo = "palabras_clave" if tabla.endswith("palabra_clave") else "senal_alarma"
        canonicos, alias = _separar(cfg.get(campo, []))
        ids: dict[str, int] = {}
        for valor, norm in canonicos:
            c = await con.execute(
                f"INSERT INTO {tabla} "
                "(dominio_id, valor, valor_normalizado, origen, activo, "
                " estado, alias_de, creado_en) "
                "VALUES (?, ?, ?, 'seed', 1, 'aprobado', NULL, ?)",
                (dominio_id, valor, norm, ahora),
            )
            ids[norm] = int(c.lastrowid)
        for valor, norm, objetivo in alias:
            await con.execute(
                f"INSERT INTO {tabla} "
                "(dominio_id, valor, valor_normalizado, origen, activo, "
                " estado, alias_de, creado_en) "
                "VALUES (?, ?, ?, 'seed', 1, 'aprobado', ?, ?)",
                (dominio_id, valor, norm, ids[normalizar(objetivo)], ahora),
            )

    for orden, pregunta in enumerate(cfg.get("preguntas", [])):
        await con.execute(
            "INSERT INTO dominio_pregunta "
            "(dominio_id, clave, texto, orden, activo, estado, creado_en) "
            "VALUES (?, ?, ?, ?, 1, 'aprobado', ?)",
            (
                dominio_id,
                pregunta.get("id", f"p{orden + 1}"),
                pregunta.get("texto", ""),
                orden,
                ahora,
            ),
        )

    for tabla, campo, valores in (
        ("dominio_especialidad", "nombre", cfg.get("especialidades", [])),
        ("dominio_prueba", "nombre", cfg.get("pruebas", [])),
        ("dominio_asociacion", "valor", cfg.get("posibles_asociaciones", [])),
        ("dominio_descartar", "valor", cfg.get("a_descartar", [])),
    ):
        for orden, valor in enumerate(valores or []):
            await con.execute(
                f"INSERT OR IGNORE INTO {tabla} "
                f"(dominio_id, {campo}, {campo}_normalizado, orden, activo, "
                f" estado, creado_en) "
                f"VALUES (?, ?, ?, ?, 1, 'aprobado', ?)",
                (dominio_id, valor, normalizar(valor), orden, ahora),
            )

    for texto in cfg.get("ejemplos", []) or []:
        await con.execute(
            "INSERT OR IGNORE INTO dominio_ejemplo "
            "(dominio_id, texto, texto_normalizado, origen, creado_por, "
            " activo, estado, creado_en) "
            "VALUES (?, ?, ?, 'seed', NULL, 1, 'aprobado', ?)",
            (dominio_id, texto, normalizar(texto), ahora),
        )

    return dominio_id


async def main() -> None:
    await db.init_db()
    datos = json.loads(RUTA.read_text(encoding="utf-8"))
    if not isinstance(datos, dict) or not datos:
        raise SystemExit(f"No se pudo leer {RUTA}")

    ahora = _ahora()
    creados: list[str] = []
    existentes: list[str] = []
    agregadas: list[str] = []

    extras: dict = {}
    if RUTA_PALABRAS.exists():
        extras = json.loads(RUTA_PALABRAS.read_text(encoding="utf-8")) or {}

    async with db.unidad_de_trabajo() as con:
        for clave, cfg in datos.items():
            async with con.execute(
                "SELECT id FROM dominio WHERE clave = ?", (clave,)
            ) as cur:
                if await cur.fetchone():
                    existentes.append(clave)
                    continue
            await _insertar_dominio(con, clave, cfg, ahora)
            creados.append(clave)

        for clave, palabras in extras.items():
            async with con.execute(
                "SELECT id FROM dominio WHERE clave = ?", (clave,)
            ) as cur:
                fila = await cur.fetchone()
            if not fila:
                continue
            dominio_id = int(fila["id"])
            for palabra in palabras or []:
                texto = (palabra or "").strip()
                norm = normalizar(texto)
                if not norm:
                    continue
                cur = await con.execute(
                    "INSERT OR IGNORE INTO dominio_palabra_clave "
                    "(dominio_id, valor, valor_normalizado, origen, activo, "
                    " estado, alias_de, creado_en) "
                    "VALUES (?, ?, ?, 'seed', 1, 'aprobado', NULL, ?)",
                    (dominio_id, texto, norm, ahora),
                )
                if cur.rowcount:
                    agregadas.append(f"{clave}:{texto}")

    if creados or agregadas:
        version = await conocimiento.publicar_version(
            "Alta/ajuste de dominios extra: "
            + ", ".join(creados + agregadas),
            "seed",
        )
        print(f"kb_version publicada: {version}")

    print(f"creados={creados}")
    print(f"palabras agregadas={agregadas}")
    print(f"ya existían={existentes}")


if __name__ == "__main__":
    asyncio.run(main())
