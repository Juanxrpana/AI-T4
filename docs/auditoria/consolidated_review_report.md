# Informe consolidado de revisión Goldfish

**Objetivo:** `docs/08-auditoria-mantenimiento.md` (líneas 1-127)
**Fecha:** 2026-12-06
**Modo:** informe consolidado, etapas 5-8
**Contexto:** `docs/09-plan-mantenimiento.md`
**Alcance:** solo AI-T4. No se revisó código ni repositorio CEMJR.

## Reviewer Status

| Revisor | Etapa | Estado |
| --- | --- | --- |
| `egm-zoom-out` | 5 | completed |
| `egm-inventive-catalyst` | 5 | completed |
| `egm-comprehension` | 6 | completed |
| `egm-design` | 7 | completed |
| `egm-structural` | 7 | completed |
| `egm-style` | 7 | completed |
| `egm-zoom-out` | 8 | completed |
| `egm-implementation-readiness` | 9 | no ejecutada: no existe plan de implementación (`DetailedRange: N/A`) |

## Descubrimiento semántico

No hay `## Detailed Implementation Plan` ni equivalentes. `FeatureRange: 1-127`; `DetailedRange: N/A`. Por eso la etapa 9 no aplica.

## Verificación independiente

| Afirmación | Resultado |
| --- | --- |
| Repositorio sin `.git` | Falso: rama `main`, commit `fd00121` |
| `docs/09` fuera del repositorio | Falso: existe con 54.976 bytes |
| `268 passed, 1 warning` | Confirmado |
| `BACKUP_ENV=1` sin GPG | Confirmado: `.env` se guarda sin cifrar (`scripts/backup_midi.sh:46,138-141,191-197`) |
| Purga de checksums por carpeta | Parcial: `checksums-*` se borra en la raíz remota (`scripts/backup_midi.sh:254`) |
| Latencia de `/orientar` | Falso: `resultados.md` mide el detector determinista (52 casos de dominio, 15 de seguridad) |
| `GET/DELETE /sesiones/{id}` | Solo API key (`main.py:1248-1269`) |
| `POST /conocimiento` | `X-Usuario-Id` sin firma (`main.py:1466`) |

## Hallazgos priorizados

### 🔴 Blockers

#### C-01. H-06 sigue abierto por defecto
- **Lentes:** design, style
- **Alcance:** línea 29; `scripts/backup_midi.sh:46,138-141,191-197`
- **Problema:** el estado dice "Resuelto (código)", pero con `BACKUP_ENV=1` y sin `BACKUP_GPG_RECIPIENT` el `.env` se archiva sin cifrar; el script solo avisa.
- **Acción:** cambiar a `Parcial/Abierto`; hacer fallar el backup si `BACKUP_ENV=1` y no hay GPG, o poner `BACKUP_ENV=0` por defecto; registrar la configuración desplegada.

#### C-02. Dos fuentes de verdad y tres superficies de estado
- **Lentes:** zoom-out, zoom-out intermedio, design, structural
- **Alcance:** §1, §3.3, §3.4, §4, columna Estado de §2, §5; `docs/09`
- **Problema:** `08` y `09` duplican M-009..M-012, indicadores y capacitación, y ya divergen (M-010 con `001-003` frente a `dominios.py`/migración 004). El estado se afirma en tres lugares con vocabularios distintos.
- **Acción:** `08` = registro de auditoría (hallazgo, evidencia ejecutada, criterio de cierre); `09` = plan vivo (registros, cronograma, indicadores, capacitación). Eliminar de `08` §3.3, §3.4 y §4; dejar puntero a `09`. Una sola taxonomía de estados, propiedad de `08` para hallazgos y de `09` para tareas.

#### C-03. Déficit de verificación tratado como déficit documental
- **Lente:** zoom-out intermedio
- **Alcance:** todo el documento
- **Problema:** los cierres son afirmaciones de código sin evidencia ejecutada en el entorno destino: no hay restauración completa, CI, despliegue del secreto ni comparación antes/después. La identidad se cierra endpoint por endpoint y deja fuera `/sesiones` y `/conocimiento`.
- **Acción:** exigir para cada cierre: comando o prueba, fecha, entorno, resultado y responsable. Sin eso, el estado máximo es `Corregido en código`, nunca `Resuelto`.

### 🟡 Major

#### C-04. H-14 sobrecerrado
- **Lentes:** zoom-out, design, style
- **Alcance:** línea 37; `docs/evaluacion/resultados.md:3,22-24,50-52`
- **Problema:** se marca "Resuelto" sin comparación antes/después ni casos reales. La métrica es del detector determinista, no de `/orientar`; `08` dice F1 0,965 y la fuente 0,97.
- **Acción:** `Parcial`; etiquetar "detector determinista, 52 casos, sin LLM"; unificar el F1 con la fuente.

#### C-05. H-05 declara evidencia no ejecutada
- **Lentes:** style, design
- **Alcance:** líneas 28, 112-120
- **Problema:** "En verificación" y "Log 02:00; restauración staging" presentan como existente algo no ejecutado.
- **Acción:** `Abierto: backups existen; restauración completa no probada`. Separar "evidencia requerida" de "evidencia obtenida". La restauración parcial de la KB hecha el 2026-12-06 puede citarse como evidencia parcial, no como cierre de H-09.

#### C-06. H-01 cerrado en términos absolutos
- **Lente:** style
- **Alcance:** línea 24
- **Problema:** las pruebas usan proveedor simulado; H-11 reconoce que falta la prueba real.
- **Acción:** `Mitigado en batería determinista; no verificado end-to-end`.

#### C-07. H-15 y matriz de trazabilidad incompletas
- **Lentes:** design, structural, zoom-out
- **Alcance:** línea 38; §5 (110-121)
- **Problema:** §5 omite H-11, H-15 y H-16, agrupa hallazgos y no registra fecha, entorno ni responsable. H-15 afirma que la matriz está completa.
- **Acción:** una fila por hallazgo con acción, evidencia, fecha, entorno y estado; o rebajar la afirmación de H-15.

#### C-08. Afirmaciones obsoletas sobre el plan
- **Lentes:** zoom-out, design, structural, style
- **Alcance:** líneas 39, 43, 67, 72, 95; H-16
- **Problema:** la línea 43 dice que el plan está versionado en `09`; la 95 dice que vive fuera del repositorio. El alcance también se contradice: "cubre el sistema completo" frente a "es del sistema PHP".
- **Acción:** eliminar las frases de conversión y §3.3; dejar una afirmación verificable sobre qué cubre `09` y qué falta.

#### C-09. Estado del repositorio y fecha incorrectos
- **Lentes:** zoom-out, structural, style, design
- **Alcance:** líneas 4, 12, 126-127
- **Problema:** se afirma que no hay `.git`; el workspace está en `main` (`fd00121`). "Actualizado: 2026-12-03" es anterior a cierres del 2026-12-06.
- **Acción:** indicar rama y commit; actualizar la fecha; eliminar la limitación de `git diff --check`.

#### C-10. HMAC sin anti-replay ni vínculo a la petición
- **Lente:** design
- **Alcance:** línea 26; `main.py:139-183,212-220`
- **Problema:** la firma cubre solo `id|rol|ts`; una captura puede reutilizarse contra cualquier endpoint privilegiado durante 300 s. Además, `REQUIERE_FIRMA_IDENTIDAD=False` deja `/orientar` sin firma y la atribución de auditoría es falsificable.
- **Acción:** nonce o caché anti-replay; firmar método, ruta y cuerpo; fallar al arrancar sin `IDENTITY_SECRET`; documentar el riesgo residual.

#### C-11. Endpoints clínicos fuera de la frontera de identidad
- **Lente:** design, zoom-out intermedio
- **Alcance:** líneas 24-27; `main.py:1248-1269,1454-1496`
- **Problema:** `GET/DELETE /sesiones/{id}` solo exigen API key y exponen/borran historial clínico. `POST /conocimiento` usa `X-Usuario-Id` sin firma como `generado_por`.
- **Acción:** registrar el hallazgo; exigir firma y rol para sesiones; firmar o validar el actor en `/conocimiento`.

#### C-12. Capacitación presentada como evidencia ejecutada
- **Lentes:** design, style
- **Alcance:** líneas 97-108
- **Problema:** guías, listas de asistencia y simulacros figuran como evidencia; fechas y participantes siguen sin confirmar.
- **Acción:** separar material previsto de evidencia ejecutada; enlazar o marcar pendiente.

#### C-13. Documento no autónomo
- **Lentes:** comprehension, structural
- **Alcance:** líneas 6, 15-16, 24-39, 62, 68, 77, 84-88, 106, 119
- **Problema:** MIDI no se define; `dominio`, `consulta`, `turno`, `evidencia_turno`, "bandas de confianza", `fallback`/`degradado`, GFS y el modelo H-03/H-04 se usan sin glosa ni enlace. Casi todas las referencias son code spans.
- **Acción:** añadir una sección breve de términos y enlazar las fuentes; o mover la explicación a `docs/02` y enlazarla.

### 🟢 Nits

#### C-14. H-08 más absoluto que el código
- **Lentes:** zoom-out, design
- **Alcance:** línea 31; `scripts/backup_midi.sh:254`
- **Acción:** acotar "ya no toca otros datos": la purga de `checksums-*` es a nivel de prefijo.

#### C-15. Cita textual inexacta de `docs/09`
- **Lentes:** structural, style
- **Alcance:** líneas 69, 70, 93
- **Acción:** citar "Pendiente", no "FALTA".

#### C-16. Convenciones divergentes entre `08` y `09`
- **Lente:** structural
- **Alcance:** tablas 10-120; numeración 1-6
- **Acción:** unificar numeración y títulos de tabla, o eliminar las tablas duplicadas.

#### C-17. Asimetría de secciones y método no operativo
- **Lente:** structural
- **Alcance:** línea 6; §5
- **Acción:** mover "Método" a sección con alcance temporal, commit y entorno; añadir intro a §5 si se conserva.

#### C-18. Warning sin identificar
- **Lentes:** comprehension, style
- **Alcance:** línea 124
- **Acción:** nombrar el warning o retirarlo.

#### C-19. Tono subjetivo
- **Lente:** style
- **Alcance:** líneas 39, 43, 92, 93, 95, 108
- **Acción:** sustituir "buena base", "mejor estructurado", "parece un error", "plan del compañero" por cobertura verificable.

#### C-20. Evidencia 403/200 incompleta
- **Lente:** style
- **Alcance:** línea 115
- **Acción:** citar 401/403/200 y los tests.

#### C-21. H-07 remite a una decisión no localizada
- **Lente:** design
- **Alcance:** línea 30
- **Acción:** enlazar la decisión o retirar la referencia.

#### C-22. Notas de conversión en altitud de auditoría
- **Lente:** zoom-out
- **Alcance:** líneas 43, 92-95
- **Acción:** mover a `09` o a un changelog.

## Matriz de trazabilidad

| Hallazgo bruto | Lente | Consolidado |
| --- | --- | --- |
| H-06 sigue activo por defecto | design, style | C-01 |
| Duplicación 08/09, tres superficies de estado | zoom-out, intermedio, design, structural | C-02 |
| Cierres sin evidencia en entorno destino | intermedio | C-03 |
| H-14 sin comparación; métrica del detector | zoom-out, design, style | C-04 |
| H-05 evidencia no ejecutada | style, design | C-05 |
| H-01 cerrado con proveedor simulado | style | C-06 |
| Matriz omite H-11/H-15/H-16 | design, structural, zoom-out | C-07 |
| Plan "fuera del repositorio"; alcance contradictorio | zoom-out, design, structural, style | C-08 |
| `.git` inexistente; fecha desfasada | zoom-out, structural, style, design | C-09 |
| HMAC sin nonce/ruta/cuerpo | design | C-10 |
| `/sesiones` y `/conocimiento` sin firma | design, intermedio | C-11 |
| Capacitación como evidencia ejecutada | design, style | C-12 |
| Términos y referencias sin definir | comprehension, structural | C-13 |
| H-08 absoluto sobre checksums | zoom-out, design | C-14 |
| Cita "FALTA" | structural, style | C-15 |
| Tablas y numeración divergentes | structural | C-16 |
| Asimetría; método no operativo | structural | C-17 |
| Warning no identificado | comprehension, style | C-18 |
| Tono subjetivo | style | C-19 |
| 403/200 sin 401 | style | C-20 |
| H-07 sin decisión enlazada | design | C-21 |
| Notas de conversión | zoom-out | C-22 |

## Orden de corrección recomendado

1. **C-01**: cerrar el riesgo del `.env` sin cifrar; es seguridad, no documentación.
2. **C-10 y C-11**: una sola frontera de identidad; incluir `/sesiones` y `/conocimiento`.
3. **C-02, C-07, C-08 y C-09**: dividir `08`/`09`, taxonomía única y estados verificables.
4. **C-04, C-05 y C-06**: recalibrar H-14, H-05 y H-01 a lo realmente probado.
5. **C-12 y C-13**: evidencia de capacitación y autosuficiencia del documento.
6. **C-14 a C-22**: limpieza editorial.

## Lectura de fondo

El documento sirve como expediente, pero hoy mezcla tres cosas: hallazgos, plan de mantenimiento y narrativa de conversión. La corrección de mayor impacto no es añadir secciones: es dejar un solo dueño por artefacto y exigir evidencia ejecutada, con fecha y entorno, antes de escribir "Resuelto".

## Artefactos de etapa

- `docs/auditoria/zoom_out_report.md`
- `docs/auditoria/comprehension_report.md`
- `docs/auditoria/critic_report.md`
- `docs/auditoria/intermediate_zoom_out_report.md`
