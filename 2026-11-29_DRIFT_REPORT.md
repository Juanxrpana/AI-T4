# Drift Report — 2026-11-29

**Target:** `docs/`, `EGM.md`, `ai/EGM.md`, `storage/EGM.md`, `design_draft.md`, `SEGURIDAD_PROMPT.md`, `guia.md`
**Scope:** merged security layer (`ai/alcance.py` + `ai/guard.py`) and current implementation. Only divergences are listed.

## EGM.md

- La sección de alcance solo menciona `ai/alcance.py`; no documenta `ai/guard.py`, `guard.detectar_ataque()`, `guard.detectar_benigno()` ni `guard.sanitizar_respuesta()`.
- El contrato de respuesta no incluye `tipo_respuesta: "fuera_de_alcance"` ni distingue ataque de seguridad de tema benigno.
- El flujo descrito no incluye el orden real: `guard.detectar_ataque()` antes de `_procesar`, `alcance.clasificar()` y `guard.detectar_benigno()` dentro, y saneado final con `guard.sanitizar_respuesta()`.

## ai/EGM.md

- La interfaz lista `ai/alcance.py` pero no `ai/guard.py`; faltan `detectar_ataque`, `detectar_benigno`, `respuesta_fuera_de_alcance`, `sanitizar_texto` y `sanitizar_respuesta`.
- El invariante “Alcance determinista” atribuye todo el bloqueo a `ai/alcance.py`; el código tiene dos capas y una respuesta `fuera_de_alcance` para ataques.
- No documenta que `ai/comun.validar_respuesta` limpia `fuera_de_alcance` ni que `ai/gemini.py` usa la validación compartida.

## storage/EGM.md

- No drift detected para este cambio de seguridad; el módulo de persistencia no cambió por la fusión de `alcance`/`guard`.

## docs/02-arquitectura-componente-inteligente.md

- C-09 “Guardrails y validación” solo cita `ai/schemas.py` y `ai/comun.py:validar_respuesta`; no incluye `ai/guard.py` ni `ai/alcance.py`.
- El diagrama y el flujo de una consulta no muestran el pre-filtro de seguridad ni la respuesta `fuera_de_alcance`.
- El aprendizaje se describe sobre `aprendido.json`; el código actual escribe propuestas y conocimiento en SQLite.
- La tabla de límites no menciona el saneado de salida ni la distinción entre ataque y tema benigno.

## docs/01-diagrama-general-caso-sistema.md

- El catálogo de casos de uso y el flujo alternativo no incluyen el rechazo de seguridad ni el tipo `fuera_de_alcance`; el sistema actual tiene un camino adicional antes del cuestionario.

## docs/03-base-de-conocimiento-relacional.md

- No drift detected para este cambio de seguridad; las tablas de conocimiento y la migración descritas coinciden con `storage/schema.sql`.

## design_draft.md

- El diseño cubre validación, confianza y modelo relacional, pero no menciona la capa de seguridad `ai/guard.py`, el tipo `fuera_de_alcance` ni la división entre ataques y temas benignos.
- No hay contradicción en el modelo de tablas: el documento ya describe tablas separadas por tipo y el código las implementa.

## SEGURIDAD_PROMPT.md

- La sección 5.1 todavía nombra `sanitizar_salida(respuesta)`; la función implementada es `sanitizar_respuesta(respuesta)`.
- La integración descrita en la sección 5.3 ya fue corregida a `guard.detectar_ataque`, pero la tabla de archivos debe reflejar también `ai/alcance.py` y el uso de `detectar_benigno`.
- El documento conserva referencias históricas a `detectar_fuera_de_alcance`; la función existe, pero el flujo principal usa `detectar_ataque` y `detectar_benigno`.

## guia.md

- No drift detected: la guía ya distingue ataque (`fuera_de_alcance`) de tema benigno (`aclaracion`) y coincide con el flujo implementado.

## docs/README.md

- Lista `04-caso-uso-componente.md`, que no existe en `docs/`.
- No registra `05-plan-defensa.md` ni `06-backups-aaPanel.md`.

## README.md

- El enlace a `docs/04-caso-uso-componente.md` está roto porque el archivo no existe.
- No enlaza `docs/05-plan-defensa.md` ni `docs/06-backups-aaPanel.md`.

## docs/05-plan-defensa.md

- Dice que `pytest` tiene 165 pruebas; la ejecución actual reporta 182.
- Dice que el repositorio tiene conflictos sin resolver; el árbol ya está resuelto y staged.
- Dice que los contratos `EGM.md` están desactualizados; sigue siendo cierto para `ai/EGM.md` y `EGM.md` en lo relativo a `guard`.

## docs/06-backups-aaPanel.md

- No drift detected para el cambio de seguridad; el runbook de backups no depende de `alcance`/`guard`.
