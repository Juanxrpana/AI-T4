# Scripts operativos (`scripts`)

## Overview

`scripts` contiene las herramientas de operación del componente: respaldo/restauración de SQLite y del proyecto, migración one-shot de la base de conocimiento, alta idempotente de dominios extra y evaluación del detector.

## Interface

### `scripts/backup_midi.sh`

Variables:

- `APP_DIR` (por defecto, carpeta padre del script).
- `BACKUP_DIR` (por defecto `/www/backup/midi`).
- `DB_PATH` (por defecto `$APP_DIR/storage/midi.db`).
- `SERVICE_NAME` (por defecto `midi`).
- `RETENTION_DAYS` (por defecto `14`).
- `BACKUP_DOTGIT` (0/1), `BACKUP_ENV` (0/1), `BACKUP_GPG_RECIPIENT`.
- `RCLONE_REMOTE`, `RCLONE_RETENTION_DAYS`.

Secuencia:

1. Valida `sqlite3`, `APP_DIR` y `DB_PATH`; usa `flock` para evitar solapamientos.
2. Copia SQLite con `.backup`, ejecuta `PRAGMA integrity_check` y `PRAGMA foreign_key_check`, y comprime con `gzip -9`.
3. Empaqueta el proyecto sin `.venv`, cachés, bases, debug, `.env` ni `.git`.
4. Guarda Git (`bundle --all`, `stash list`, `status`, parches) si existe `.git`.
5. Copia `.env` (si `BACKUP_ENV=1`), unidad systemd y configuración de Supervisor; cifra con GPG si hay destinatario.
6. Genera `checksums-<fecha>.sha256`.
7. Copia a rclone si `RCLONE_REMOTE` está definido y aplica retención remota opcional.
8. Rota GFS: domingo a `weekly/`, día 1 a `monthly/`, con enlaces duros.
9. Purga diarios, semanales y mensuales según retención.

### `scripts/validar_kb.py`

- Valida la KB SQLite sin modificarla.
- Detecta dominios sin preguntas o sin palabras clave, duplicados normalizados, valores vacíos, huérfanos y procedencia incompleta.
- Imprime una tabla de procedencia (origen, curador, confianza, preguntas, palabras, señales) y listas de errores/advertencias.
- `--json` para integración y `--estricto` para fallar también con advertencias.
- Uso: `venv/bin/python3 scripts/validar_kb.py --db storage/midi.db`.

### `scripts/seed_kb.py`

- Ejecuta `storage.db.init_db()`, que siembra la KB si está vacía (`seed_kb.sembrar_si_vacio`) y publica la versión inicial.
- Reporta el número de dominios/preguntas y la `kb_version` activa.
- Es una migración one-shot: no se ejecuta en cada arranque; `init_db` solo siembra si la KB está vacía.

### `scripts/agregar_dominios.py`

- Lee `knowledge/dominios_extra.json` y `knowledge/palabras_extra.json`.
- Inserta los dominios que falten con `origen = 'seed'` y agrega palabras clave faltantes a dominios existentes.
- Es idempotente: no duplica ni sobrescribe; publica una `kb_version` solo si insertó algo.
- Uso: `venv/bin/python3 scripts/agregar_dominios.py`.

### `scripts/evaluar_componente.py`

- Lee `tests/evaluacion/casos.json`.
- Mide detección de dominio (precisión, recall, F1, matriz de confusión), seguridad (ataques, saludos, benignos, permitidos), latencia y métricas de SQLite.
- No llama al LLM: es reproducible y barato.
- Escribe `docs/evaluacion/resultados.md` y `docs/evaluacion/resultados.csv`.

### `scripts/restaurar_kb.py`

- Restaura solo las tablas de la KB (`dominio*`, `kb_version*`, `dominio_aprendido`, `config_aprendizaje`) desde un backup SQLite.
- Respalda la base actual antes de escribir y conserva sesiones, mensajes, consultas, turnos, evidencia y auditoría.
- `--fusionar` añade solo los dominios que falten y conserva la KB actual; sin el flag reemplaza la KB completa.
- Uso: `venv/bin/python3 scripts/restaurar_kb.py --desde /tmp/midi-backup.db --fusionar`.
- Detén el servicio antes de ejecutarlo y arráncalo después.

## Invariants

- **Idempotente y seguro.** `flock` impide dos backups simultáneos; `umask 077` restringe permisos.
- **Copia consistente.** SQLite se copia con `.backup`, no con `cp` en caliente.
- **Verificación.** Un backup sin `integrity_check`, `foreign_key_check` y checksums no se considera válido.
- **Secretos.** `.env` no se incluye en el tar del proyecto; si se incluye en configuración, debe cifrarse con GPG.
- **Sin escritura clínica.** El script solo lee la base local y escribe en `BACKUP_DIR`.
- **Seed único.** `seed_kb.py` no debe ejecutarse contra una KB activa sin respaldo previo.
- **Altas idempotentes.** `agregar_dominios.py` no duplica ni sobrescribe dominios; solo inserta los que faltan y publica si hubo cambios.
- **Evaluación reproducible.** `evaluar_componente.py` no llama al LLM y no escribe en la base; solo lee la KB y la auditoría.
- **Validación read-only.** `validar_kb.py` solo lee SQLite; no corrige datos ni escribe en la KB.

## Side Effects

- Creación de archivos en `BACKUP_DIR` (`db/`, `files/`, `config/`, `git/`, `weekly/`, `monthly/`).
- Ejecución de `sqlite3`, `tar`, `gzip`, `git`, `gpg` y `rclone` si están disponibles.
- Lectura de `storage/midi.db` y del proyecto.
- Sin cambios en MariaDB ni en la base clínica.

## Verification

- `bash -n scripts/backup_midi.sh` en Linux/VPS.
- Ejecución manual con un `BACKUP_DIR` temporal y revisión de `backup.log`.
- Simulacro de restauración con `PRAGMA integrity_check` y `PRAGMA foreign_key_check`.
- `python scripts/validar_kb.py --db storage/midi.db` y revisión de errores/procedencia.
- `python scripts/seed_kb.py` sobre una base temporal y verificación de `kb_version`.
- `python scripts/agregar_dominios.py` sobre una base temporal y segunda ejecución para comprobar idempotencia.
- `python scripts/evaluar_componente.py` y revisión de `docs/evaluacion/resultados.md`.
