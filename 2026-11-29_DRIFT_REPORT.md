# Drift Report — 2026-11-29 (post-fix)

**Target:** `docs/`, `EGM.md`, `ai/EGM.md`, `storage/EGM.md`, `design_draft.md`, `SEGURIDAD_PROMPT.md`, `guia.md`
**Scope:** merged security layer (`ai/alcance.py` + `ai/guard.py`), documentation links and current implementation.

## EGM.md

No drift detected.

## ai/EGM.md

No drift detected.

## storage/EGM.md

No drift detected.

## docs/02-arquitectura-componente-inteligente.md

No drift detected.

## docs/01-diagrama-general-caso-sistema.md

No drift detected.

## docs/03-base-de-conocimiento-relacional.md

No drift detected.

## design_draft.md

No drift detected. La seguridad se declara fuera de este diseño y se enlaza a `SEGURIDAD_PROMPT.md`.

## SEGURIDAD_PROMPT.md

No drift detected.

## guia.md

No drift detected.

## docs/README.md

No drift detected. Se retiró el enlace a `04-caso-uso-componente.md` y se enlazaron los documentos operativos 05, 06 y 07.

## README.md

No drift detected. Se retiró el enlace roto a `04-caso-uso-componente.md` y se enlazaron plan de defensa, backups y drift report.

## docs/05-plan-defensa.md

- Pendiente: no existen contratos `EGM.md` para `context/php`, `scripts/` y `storage/migrations/`; solo `storage/migrations/README.md`.
- Pendiente: `REPASO.md` sigue diciendo 32 pruebas; la suite actual tiene 182.
- Pendiente: `SEGURIDAD_PROMPT.md` no está enlazado desde el índice de documentación; sí desde el README principal.

## docs/06-backups-aaPanel.md

No drift detected.

## docs/07-justificacion-backups.md

No drift detected.

## scripts/backup_midi.sh

No drift detected respecto al runbook 06. No se pudo ejecutar `bash -n` en Windows porque no hay Bash instalado; la validación real debe hacerse en el VPS.
