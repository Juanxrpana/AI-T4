# Goldfish Review Report — Zoom Out inicial (Etapa 5)

**Objetivo:** `docs/08-auditoria-mantenimiento.md` (líneas 1-127)
**Revisores:** `egm-zoom-out`, `egm-inventive-catalyst`
**Estándar:** `zoom-out-standard.md`
**Contexto:** `docs/09-plan-mantenimiento.md`

## Reviewer Status

| Reviewer | Estado |
| --- | --- |
| `egm-zoom-out` | completed |
| `egm-inventive-catalyst` | completed |

## Catalizador inventivo

No false compromise detected. El documento registra brechas de ejecución y verificación pendientes; no presenta ningún sacrificio arquitectónico como ley inevitable. La única inconsistencia detectable es editorial: las líneas 39, 43 y 95 discrepan sobre si el plan ya está versionado en `docs/09`.

## Hallazgos

### 1. Duplicación de fuentes de verdad con `docs/09` — Severidad: Major
- **Alcance:** líneas 39-95 (§3 completa, tablas 3.2, 3.3, 3.4) y fila H-16.
- **Razonamiento:** `docs/09-plan-mantenimiento.md` ya contiene M-009 a M-012, el contraste con el `.docx`, la matriz de defectos y sus propios indicadores. Mantener en `docs/08` otra tabla de registros y otra lista de indicadores crea dos registros del mismo artefacto que divergirán: `09` describe M-010 con `dominios.py` y migración 004, mientras `08` sigue diciendo `001-003`. Las recomendaciones de 3.2 y 3.4 no tienen código, responsable ni estado, por lo que no son auditables. Varios indicadores de 3.4 no tienen instrumentación ni consumidor definido.
- **Recomendación:** `08` registra hallazgos y evidencia; `09` es la única fuente de plan, registros e indicadores. Lo no absorbido por `09` debe quedar como delta con ID y dueño, o retirarse.

### 2. Afirmaciones obsoletas sobre la ubicación del plan — Severidad: Major
- **Alcance:** líneas 39, 43, 95 y fila H-16.
- **Razonamiento:** la línea 43 afirma que el plan consolidado ya está versionado en `09`; la línea 95 recomienda convertirlo y versionarlo "porque ahora vive fuera del repositorio"; H-16 repite que está "fuera del repositorio". La causa es una actualización parcial (2026-12-03): se añadió el enlace sin borrar el diagnóstico anterior.
- **Recomendación:** dejar una sola afirmación verificable y eliminar las frases de conversión.

### 3. Estado del repositorio incorrecto — Severidad: Major
- **Alcance:** líneas 12 y 127.
- **Razonamiento:** ambas afirman que la copia no incluye `.git` y que `git diff --check` no es verificable. El workspace actual es un repositorio en `main`, commit `fd00121`.
- **Recomendación:** indicar rama y commit; eliminar la limitación obsoleta.

### 4. H-14 cerrado sin la evidencia que el propio hallazgo exige — Severidad: Major
- **Alcance:** línea 37 y su reflejo en M-012/§5.
- **Razonamiento:** H-14 pedía línea base **y comparación antes/después**. `docs/evaluacion/resultados.md` contiene una sola medición sobre 52 casos de dominio y 15 de seguridad, sin comparativo; además la latencia es del detector determinista, no de `/orientar`. Marcar "Resuelto" una comparación inexistente es un sobrecierre.
- **Recomendación:** cambiar a `Parcial` y etiquetar el alcance real de la métrica.

### 5. H-15 declara una matriz "completa" que no lo es — Severidad: Major
- **Alcance:** línea 38 y §5 (líneas 112-121).
- **Razonamiento:** §5 omite H-11, H-15 y H-16 y agrupa H-01/H-02 y H-03/H-04. El entregable central del hallazgo queda incompleto mientras el estado afirma lo contrario.
- **Recomendación:** una fila por hallazgo con acción, evidencia y estado de cierre.

### 6. Detalles de conversión en altitud de auditoría — Severidad: Nit
- **Alcance:** §3.5 (líneas 92-95) y línea 43 ("Revisé los dos `.docx`").
- **Razonamiento:** el rótulo mal copiado del Cuadro 55 y la comparación entre borradores son notas de conversión, propias de `09` o de un changelog, no hallazgos del componente.
- **Recomendación:** mover o retirar.

### 7. H-08 más absoluto que el código — Severidad: Nit
- **Alcance:** línea 31 frente a `scripts/backup_midi.sh:254`.
- **Razonamiento:** la purga general es por carpeta y patrón, pero la de checksums sigue siendo a nivel de prefijo raíz (`rclone delete "$RCLONE_REMOTE" --max-depth 1 --include "checksums-*.sha256"`). El riesgo es bajo por el patrón y la exigencia de remoto dedicado, pero "ya no toca otros datos" es más absoluto que el código.
- **Recomendación:** acotar la afirmación y enlazar la línea del script.
