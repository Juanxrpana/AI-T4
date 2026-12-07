"""Persistencia de dominios aprendidos desde conversaciones.

Un dominio aprendido se guarda como filas normales en `dominio` y sus tablas
hijas; no hay JSON de dominio. `dominio_aprendido` registra de qué consulta
salió y permite revertirlo. `config_aprendizaje` guarda los umbrales para no
tener que tocar código al ajustarlos.
"""

import logging
from datetime import datetime, timezone

from ai.evidencia import normalizar
from storage import conocimiento
from storage.db import conectar, unidad_de_trabajo

logger = logging.getLogger("asistente.dominios")

_DEFAULTS = {
    "activo": "1",
    "min_preguntas": "3",
    "similitud_duplicado": "0.65",
    "max_por_conversacion": "1",
}


def _ahora() -> str:
    return datetime.now(timezone.utc).isoformat()


async def config() -> dict:
    """Lee `config_aprendizaje`; si falta, usa los valores por defecto."""
    valores = dict(_DEFAULTS)
    try:
        con = await conectar()
        try:
            async with con.execute(
                "SELECT clave, valor FROM config_aprendizaje"
            ) as cur:
                for fila in await cur.fetchall():
                    valores[fila["clave"]] = fila["valor"]
        finally:
            await con.close()
    except Exception:
        logger.warning(
            "No se pudo leer config_aprendizaje; se usan valores por defecto"
        )
    return valores


async def registrar(
    candidato: dict,
    *,
    consulta_id: int | None,
    evidencia_turno_id: int | None,
    generado_por: str | None,
    confianza: float | None,
    db=None,
) -> int | None:
    """Inserta dominio, hijos y auditoría. Devuelve el `dominio_id`."""

    async def _insertar(con) -> int | None:
        ahora = _ahora()
        async with con.execute(
            "SELECT id FROM dominio WHERE clave = ?", (candidato["clave"],)
        ) as cur:
            if await cur.fetchone():
                return None

        cur = await con.execute(
            "INSERT INTO dominio "
            "(clave, nombre, min_preguntas, max_preguntas, activo, "
            " creado_en, actualizado_en, origen, confianza, curador) "
            "VALUES (?, ?, ?, ?, 1, ?, ?, 'aprendido', ?, ?)",
            (
                candidato["clave"],
                candidato["nombre"],
                candidato["min_preguntas"],
                candidato["max_preguntas"],
                ahora,
                ahora,
                confianza,
                generado_por or "aprendizaje automático",
            ),
        )
        dominio_id = int(cur.lastrowid)

        for valor in candidato["palabras_clave"]:
            await con.execute(
                "INSERT OR IGNORE INTO dominio_palabra_clave "
                "(dominio_id, valor, valor_normalizado, origen, activo, "
                " estado, alias_de, creado_en) "
                "VALUES (?, ?, ?, 'aprendido', 1, 'aprobado', NULL, ?)",
                (dominio_id, valor, normalizar(valor), ahora),
            )

        for valor in candidato["senal_alarma"]:
            await con.execute(
                "INSERT OR IGNORE INTO dominio_senal_alarma "
                "(dominio_id, valor, valor_normalizado, origen, activo, "
                " estado, alias_de, creado_en) "
                "VALUES (?, ?, ?, 'aprendido', 1, 'aprobado', NULL, ?)",
                (dominio_id, valor, normalizar(valor), ahora),
            )

        for orden, pregunta in enumerate(candidato["preguntas"]):
            await con.execute(
                "INSERT OR IGNORE INTO dominio_pregunta "
                "(dominio_id, clave, texto, orden, activo, estado, creado_en) "
                "VALUES (?, ?, ?, ?, 1, 'aprobado', ?)",
                (
                    dominio_id,
                    pregunta["clave"],
                    pregunta["texto"],
                    orden,
                    ahora,
                ),
            )

        for tabla, campo, valores in (
            ("dominio_especialidad", "nombre", candidato["especialidades"]),
            ("dominio_prueba", "nombre", candidato["pruebas"]),
            ("dominio_asociacion", "valor", candidato["posibles_asociaciones"]),
            ("dominio_descartar", "valor", candidato["a_descartar"]),
        ):
            for orden, valor in enumerate(valores):
                await con.execute(
                    f"INSERT OR IGNORE INTO {tabla} "
                    f"(dominio_id, {campo}, {campo}_normalizado, orden, activo, "
                    f" estado, creado_en) "
                    f"VALUES (?, ?, ?, ?, 1, 'aprobado', ?)",
                    (dominio_id, valor, normalizar(valor), orden, ahora),
                )

        for texto in candidato["ejemplos"]:
            await con.execute(
                "INSERT OR IGNORE INTO dominio_ejemplo "
                "(dominio_id, texto, texto_normalizado, origen, creado_por, "
                " activo, estado, creado_en) "
                "VALUES (?, ?, ?, 'aprendido', ?, 1, 'aprobado', ?)",
                (dominio_id, texto, normalizar(texto), generado_por, ahora),
            )

        await con.execute(
            "INSERT INTO dominio_aprendido "
            "(dominio_id, consulta_id, evidencia_turno_id, motivo, "
            " especialidad, confianza, generado_por, estado, creada_en) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 'activo', ?)",
            (
                dominio_id,
                consulta_id,
                evidencia_turno_id,
                candidato["motivo"],
                candidato["especialidades"][0],
                confianza,
                generado_por,
                ahora,
            ),
        )
        return dominio_id

    if db is not None:
        return await _insertar(db)
    async with unidad_de_trabajo() as con:
        return await _insertar(con)


async def publicar(candidato: dict) -> None:
    """Publica una `kb_version` para que el dominio aprendido sea trazable."""
    try:
        await conocimiento.publicar_version(
            f"Dominio aprendido: {candidato['nombre']}", "aprendizaje"
        )
    except Exception:
        logger.exception(
            "El dominio %s se guardó, pero no se pudo publicar la kb_version",
            candidato.get("clave"),
        )
    finally:
        conocimiento.invalidar_cache()


async def listar(limite: int = 100) -> list[dict]:
    con = await conectar()
    try:
        async with con.execute(
            "SELECT a.id, a.dominio_id, d.clave, d.nombre, a.motivo, "
            "       a.especialidad, a.confianza, a.generado_por, a.estado, "
            "       a.creada_en, a.revertido_en, a.revertido_por "
            "FROM dominio_aprendido a "
            "JOIN dominio d ON d.id = a.dominio_id "
            "ORDER BY a.id DESC LIMIT ?",
            (max(1, min(int(limite), 500)),),
        ) as cur:
            filas = await cur.fetchall()
        return [dict(fila) for fila in filas]
    finally:
        await con.close()


async def revertir(clave: str, actor_id: str) -> bool:
    """Desactiva un dominio aprendido y republica la KB."""
    clave = (clave or "").strip()
    if not clave:
        return False

    async with unidad_de_trabajo() as con:
        async with con.execute(
            "SELECT id FROM dominio WHERE clave = ? AND origen = 'aprendido'",
            (clave,),
        ) as cur:
            fila = await cur.fetchone()
        if not fila:
            return False

        ahora = _ahora()
        await con.execute(
            "UPDATE dominio SET activo = 0, actualizado_en = ? WHERE id = ?",
            (ahora, fila["id"]),
        )
        await con.execute(
            "UPDATE dominio_aprendido SET estado = 'revertido', "
            "revertido_en = ?, revertido_por = ? "
            "WHERE dominio_id = ? AND estado = 'activo'",
            (ahora, actor_id, fila["id"]),
        )

    await publicar({"clave": clave, "nombre": clave})
    return True
