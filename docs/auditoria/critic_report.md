# Goldfish Review Report — Crítica (Etapa 7)

**Objetivo:** `docs/08-auditoria-mantenimiento.md` (líneas 1-127)
**Revisores:** `egm-design`, `egm-structural`, `egm-style`
**Estándar de referencia:** `feature-spec-standard.md` (aplicado solo donde corresponde a un registro de auditoría)

## Reviewer Status

| Reviewer | Estado |
| --- | --- |
| `egm-design` | completed |
| `egm-structural` | completed |
| `egm-style` | completed |

## Blockers

### 1. H-06 sigue activo por defecto — Severidad: Blocker
- **Lentes:** `egm-design`, `egm-style`
- **Alcance:** línea 29; `scripts/backup_midi.sh:46,138-141,191-197`.
- **Hallazgo:** H-06 figura como "Resuelto (código)", pero el comportamiento por defecto mantiene el riesgo original: `BACKUP_ENV=1` y, sin `BACKUP_GPG_RECIPIENT`, el `.env` se guarda en un `.tar.gz` sin cifrar; el script solo registra un aviso. Soportar una opción no mitiga la configuración desplegada.
- **Recomendación:** cambiar el estado a `Parcial/Abierto`; aplicar cierre fail-closed (si `BACKUP_ENV=1` y no hay destinatario GPG, abortar) o invertir el valor por defecto a `BACKUP_ENV=0`; exigir evidencia de la configuración desplegada.

## Major

### 2. Trazabilidad incompleta — Severidad: Major
- **Lentes:** `egm-design`, `egm-structural`
- **Alcance:** líneas 38 y 110-120.
- **Hallazgo:** H-15 afirma que la "matriz completa" está en el documento, pero §5 omite H-11, H-15 y H-16; además agrupa hallazgos y no distingue código, despliegue y verificación.
- **Recomendación:** una fila por hallazgo con acción, responsable, fecha objetivo, evidencia y estado de cierre; si no se completa, rebajar la afirmación.

### 3. H-14 sobrecerrado — Severidad: Major
- **Lentes:** `egm-design`, `egm-style`
- **Alcance:** línea 37; `docs/evaluacion/resultados.md:3,22-24,50-52,63`.
- **Hallazgo:** H-14 se marca "Resuelto" sin "casos reales" ni comparación antes/después. La evaluación mide el detector determinista sobre 52 casos de dominio y 15 de seguridad; declara "latencia real: sin datos". Los p50/p95 de 1,19/3,59 ms son latencia del detector, no del flujo completo. `08` dice F1 macro 0,965 y la fuente 0,97.
- **Recomendación:** cambiar a `Parcial`; etiquetar el alcance de la métrica; añadir comparación y casos reales o retirar la afirmación.

### 4. HMAC sin anti-replay ni vínculo a la petición — Severidad: Major
- **Lente:** `egm-design`
- **Alcance:** línea 26; `main.py:139-183,212-220`.
- **Hallazgo:** la firma cubre solo `id|rol|ts`; no vincula método, ruta, cuerpo ni nonce. Dentro de la ventana de 300 s, una cabecera capturada puede reutilizarse contra cualquier endpoint privilegiado. Tampoco se documenta que `REQUIERE_FIRMA_IDENTIDAD=False` permite identidad sin firmar en `/orientar`.
- **Recomendación:** añadir nonce o caché anti-replay, vincular la firma a método/ruta/cuerpo, fallar al arrancar sin `IDENTITY_SECRET` y registrar el riesgo residual.

### 5. Endpoints clínicos fuera del modelo de identidad — Severidad: Major
- **Lente:** `egm-design`
- **Alcance:** líneas 24-27; `main.py:1248-1269,1454-1496`.
- **Hallazgo:** `GET/DELETE /sesiones/{session_id}` solo exigen API key y exponen o borran historial clínico. `POST /conocimiento` usa `X-Usuario-Id` sin firmar como `generado_por`.
- **Recomendación:** incorporarlos al registro de hallazgos y exigir identidad firmada y rol para lectura/borrado de sesiones.

### 6. Contradicción sobre el plan de mantenimiento — Severidad: Major
- **Lentes:** `egm-design`, `egm-structural`, `egm-style`
- **Alcance:** líneas 39, 43, 67, 72, 95; H-16.
- **Hallazgo:** la línea 43 dice que el plan ya está versionado en `docs/09`; la 95 afirma que "ahora vive fuera del repositorio". §3.3 se titula "Registros MIDI que faltan en el plan" y duplica la tabla de `09`. El estado "Contrastado" no es un cierre verificable.
- **Recomendación:** reconciliar ambas afirmaciones; eliminar la sección duplicada o calibrarla a "el `.docx` consolidado no incluye M-009-M-012; la versión Markdown sí".

### 7. Capacitación presentada como evidencia ejecutada — Severidad: Major
- **Lentes:** `egm-design`, `egm-style`
- **Alcance:** líneas 97-108.
- **Hallazgo:** la tabla presenta guías, listas de asistencia y casos como "Evidencia", pero no hay enlaces ni artefactos, y `docs/09` mantiene fechas y participantes sin confirmar.
- **Recomendación:** separar "material previsto" de "evidencia ejecutada" y marcar lo pendiente.

### 8. Sin taxonomía de estados ni criterios de cierre — Severidad: Major
- **Lentes:** `egm-design`, `egm-structural`
- **Alcance:** líneas 4, 8-127.
- **Hallazgo:** se mezclan "Resuelto (código)", "Parcial", "En verificación", "Contrastado", "En curso" y "Abierto" sin indicar qué evidencia cierra cada uno. Tampoco se define qué separa severidad Alta de Media. El documento termina sin bloque de cierre/aprobación.
- **Recomendación:** estados únicos (`Abierto / Corregido en código / Desplegado / Verificado con evidencia`) y exigir commit, fecha, responsable y entorno.

### 9. Fecha de actualización desfasada — Severidad: Major
- **Lentes:** `egm-structural`, `egm-style`
- **Alcance:** línea 4 frente a líneas 13, 26, 27, 30, 33, 37 y 38.
- **Hallazgo:** "Actualizado: 2026-12-03" es anterior a varios cierres fechados el 2026-12-06.
- **Recomendación:** actualizar la fecha y registrar commit.

### 10. H-01 cerrado en términos absolutos — Severidad: Major
- **Lente:** `egm-style`
- **Alcance:** línea 24.
- **Hallazgo:** las pruebas de `guard`/`alcance` usan un proveedor simulado (`monkeypatch`); H-11 ya reconoce que falta la prueba contra proveedores reales. "Resuelto" convierte una mitigación acotada en cierre absoluto.
- **Recomendación:** calibrar a "Mitigado en la batería determinista; no verificado end-to-end".

### 11. H-05 declara evidencia no ejecutada — Severidad: Major
- **Lente:** `egm-style`
- **Alcance:** líneas 28, 112-120.
- **Hallazgo:** "En verificación" y "Log 02:00; restauración staging" presentan como existente una evidencia no ejecutada. `docs/07` reconoce que la restauración mensual aún no se ejecuta en el VPS.
- **Recomendación:** calibrar a "Abierto: script revisado estáticamente; ejecución y restauración no confirmadas"; renombrar la columna a "Evidencia requerida".

## Nits

### 12. Enlaces y referencias — Severidad: Nit
- **Lentes:** `egm-structural`, `egm-comprehension`
- **Alcance:** líneas 6, 28-34, 37, 43, 79, 125.
- **Hallazgo:** existe un solo enlace relativo (línea 43); el resto son code spans. Todos los destinos existen, pero §6 declara "enlaces sin roturas" sin enlazar las evidencias.

### 13. Cita textual inexacta de `docs/09` — Severidad: Nit
- **Lentes:** `egm-structural`, `egm-style`
- **Alcance:** líneas 69, 70, 93.
- **Hallazgo:** `docs/09` dice "Pendiente" para 5.3.5 y Referencias, no "FALTA".

### 14. Convenciones divergentes entre `08` y `09` — Severidad: Nit
- **Alcance:** tablas sin título (líneas 10-120) y numeración `1.`-`6.` frente a `5.1`-`5.5`.
- **Hallazgo:** el mismo corpus usa dos convenciones de tablas y numeración.

### 15. Asimetría de secciones — Severidad: Nit
- **Alcance:** §5 (líneas 110-121).
- **Hallazgo:** §3 tiene cinco H3; §1, §2, §4, §5 y §6 no tienen ninguno, y §5 abre directamente con tabla, sin párrafo introductorio.

### 16. "Método" no operativo — Severidad: Nit
- **Alcance:** línea 6.
- **Hallazgo:** el método figura como viñeta de metadatos, no como sección, y no fija alcance temporal, commit ni entorno de ejecución de `pytest`.

### 17. Warning sin identificar — Severidad: Nit
- **Alcance:** línea 124.
- **Hallazgo:** "268 passed, 1 warning" no dice qué warning es.

### 18. Tono subjetivo e informal — Severidad: Nit
- **Alcance:** líneas 39, 43, 92, 93, 95, 108.
- **Hallazgo:** "Es una buena base", "El segundo está mejor estructurado", "parece un error de copia", "eso no se puede presentar como cerrado" y "el plan del compañero" son valoraciones o coloquialismos.
- **Recomendación:** calibrar a cobertura verificable y denominar "plan institucional (documento consolidado)".

### 19. Evidencia 403/200 incompleta — Severidad: Nit
- **Alcance:** línea 115.
- **Hallazgo:** las pruebas de H-03/H-04 cubren 401, 403 y 200; "Prueba 403/200" omite el rechazo por falta de firma.

### 20. H-07 remite a una decisión no localizada — Severidad: Nit
- **Alcance:** línea 30.
- **Hallazgo:** la "decisión documentada" de copia remota solo diaria no se localizó en `docs/06`/`docs/07`.

## No aplicables del estándar

Arquitectura propuesta, metas/no-metas de producto y regla de alternativas de una funcionalidad nueva no corresponden a un registro de auditoría. Sí son exigibles, y quedan parcialmente cubiertos, el problema, el alcance, los riesgos residuales y la trazabilidad evidencia → cierre.
