# Migraciones SQLite (`storage/migrations`)

## Overview

Este directorio contiene las migraciones incrementales del esquema SQLite de MIDI. `storage/db.py:migrar()` las aplica en orden lexicográfico, una sola vez, y registra su checksum en `schema_migrations`. El esquema base de la Fase 1 vive en `storage/schema.sql`.

## Interface

| Archivo | Contenido |
|---|---|
| `001_evidencia_y_outbox.sql` | `evidencia_turno`, `evidencia_componente`, `turno_dominio_candidato`, `validacion`, `validacion_evento`, `auditoria_outbox` e índice único de auditoría. |
| `002_validaciones_propuestas.sql` | `acceso_caso` y `propuesta_conocimiento`. |
| `003_normalizacion_operativa.sql` | `sesion_estado`, `memoria_dato`, `memoria_embedding`, `auditoria_respuesta`, backfill y triggers. |
| `004_aprendizaje_dominios.sql` | `dominio.origen`, `dominio.confianza`, `dominio_aprendido` y `config_aprendizaje`. |

`storage/db.py` añade de forma aditiva columnas a bases antiguas (`mensajes.consulta_id/turno_id`, `auditoria.consulta_id/turno_id/resultado/error_code/idempotency_key`, `turno.respuesta_json`) antes de aplicar las migraciones.

## Invariants

- **Orden lexicográfico.** El nombre del archivo define el orden; no se renombran migraciones ya aplicadas.
- **Una sola aplicación.** `schema_migrations` guarda `version`, `checksum` y `aplicada_en`; si el checksum cambia, el arranque falla.
- **Idempotencia del DDL.** Las migraciones usan `CREATE TABLE IF NOT EXISTS`, `CREATE INDEX IF NOT EXISTS` y `INSERT OR IGNORE` cuando corresponde.
- **Sin edición retroactiva.** Un cambio de esquema se añade como archivo nuevo, no se reescribe uno aplicado.
- **FK y WAL.** Las tablas nuevas usan FK con `ON DELETE` explícito; la conexión activa `PRAGMA foreign_keys = ON`.
- **Una evidencia por turno.** `evidencia_turno.turno_id` es UNIQUE; `validacion.evidencia_turno_id` también.
- **Auditoría idempotente.** `auditoria.idempotency_key` es UNIQUE y el outbox usa `INSERT OR IGNORE`.

## Side Effects

- Creación/alteración de tablas, índices y triggers en `storage/midi.db`.
- Backfill de tablas sombra en `003`.
- Registro de la versión y checksum en `schema_migrations`.
- Sin llamadas HTTP ni cambios en MariaDB.

## Verification

- `python -m compileall storage` (cuando haya Python).
- `python -m pytest -q tests/test_migracion_kb.py tests/test_normalizacion_operativa.py tests/test_transaccion.py`.
- Sobre una copia de `storage/midi.db`: `PRAGMA foreign_key_check` debe devolver `[]` y `PRAGMA integrity_check` debe devolver `ok`.
- En el VPS: arrancar el servicio y comprobar `GET /salud`.
