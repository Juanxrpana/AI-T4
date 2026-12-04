# Drift Report — 2026-12-03

**Target:** documentación activa (`docs/`, `README.md`, contratos `EGM.md` de raíz/`ai`/`config`/`storage`/`tools`/`deploy`, `deploy/README.md`, `design_draft.md`, `guia.md`, `SEGURIDAD_PROMPT.md`).
**Método:** lectura estática del código, esquema SQL, migraciones, pruebas y documentos; sin ejecución de la suite.
**Entorno:** no hay Python instalado, no hay Bash y no existen `storage/midi.db` ni `.git` en esta copia. Las afirmaciones que dependen de ellos se marcan como no verificables.
**Nota:** este reporte se generó como diagnóstico. Las correcciones de documentación derivadas de él se aplicaron el 2026-12-03; los bullets describen el estado previo y se conservan como evidencia.

## Resumen de prioridad alta

- El **aprendizaje automático de dominios** (`ai/dominios.py`, `storage/dominios_aprendidos.py`, migración `004`) existe en el código pero no está documentado en los contratos ni en `docs/`; además contradice la invariante “Sin aprendizaje implícito”.
- `docs/03` sigue describiendo la KB como JSON/propuesta y con nombres de tablas que ya no existen; el runtime lee SQLite y el esquema real está en `storage/schema.sql` + migraciones `001`–`004`.
- `storage/EGM.md` y `ai/EGM.md` están desactualizados respecto de módulos, tablas, migraciones y funciones nuevas.
- `context/php/ControllerChat.php` no envía `peticion_id`, aunque `EGM.md` dice que PHP lo agrega.
- Las cifras de pruebas (`165`, `182`) y del estado Git no son verificables en esta copia; hay inconsistencias entre documentos.
- El runbook de backups se contradice sobre el usuario y el gestor del servicio (`www`/`root`, `systemd`/`Supervisor`).

## README.md

No drift detected. Los enlaces relativos del índice resuelven correctamente.

## EGM.md

- No documenta los endpoints nuevos `GET /dominios/aprendidos` y `POST /dominios/{clave}/revertir` de `main.py`.
- El flujo dice que PHP agrega `peticion_id` antes de llamar a `POST /orientar`; `context/php/ControllerChat.php` solo envía `consulta` y `session_id`, y `main.py` genera un UUID con advertencia cuando falta.
- No documenta el aprendizaje automático de dominios (`ai/dominios.py`, `storage/dominios_aprendidos.py`, migración `004`) ni que al cerrar el flujo general `main.py` llama a `aprendizaje.construir_candidato(...)` y, si pasa los filtros, publica el dominio. `ai/EGM.md` conserva la invariante “Sin aprendizaje implícito”, que contradice ese flujo.
- La sección “Funciones internas relevantes” omite `_cierre_general`, `_respuesta_pregunta`, `_pregunta_pendiente`, `_respuesta_emergencia`, `_accion` e `_indexar_memoria`, que participan en el flujo actual.
- El diagrama de flujo no menciona la detección de cambio de tema (`cuestionario.es_cambio_de_tema` / `reiniciar_estado`) que ocurre antes de `_flujo_cuestionario`.

## ai/EGM.md

- No documenta `ai/dominios.py` (aprendizaje automático de dominios) ni `tests/test_dominios_aprendidos.py`.
- No documenta `cuestionario.es_cambio_de_tema`, `cuestionario.reiniciar_estado` ni `cuestionario.resumen_contexto`, usados por `main.py`.
- La invariante “Sin aprendizaje implícito” contradice el flujo real descrito arriba: `main._procesar` no llama a `aprender_ejemplo`, pero sí crea dominios nuevos desde el cierre general.
- La lista de verificación no incluye `tests/test_dominios_aprendidos.py` ni `tests/test_cambio_tema.py`.

## config/EGM.md

- `HISTORIAL_MESES` se documenta como “ventana de controles clínicos”, pero no tiene ninguna referencia en runtime; la ventana efectiva la decide `apiControlesPaciente` en PHP.

## storage/EGM.md

- No documenta la migración `004_aprendizaje_dominios.sql`.
- No documenta el módulo `storage/dominios_aprendidos.py` (`config`, `registrar`, `publicar`, `listar`, `revertir`) ni las tablas `dominio_aprendido` y `config_aprendizaje`.
- No documenta las columnas añadidas por la migración `004`: `dominio.origen` y `dominio.confianza`.
- La lista de migraciones se detiene en `003_normalizacion_operativa.sql` y no incluye el aprendizaje de dominios.

## storage/migrations/README.md

- El ejemplo `003_outbox.sql` ya no existe; los archivos reales son `001_evidencia_y_outbox.sql`, `002_validaciones_propuestas.sql`, `003_normalizacion_operativa.sql` y `004_aprendizaje_dominios.sql`.

## tools/EGM.md

No drift detected.

## deploy/EGM.md

No drift detected. El contrato coincide con `deploy/install-midi-service.sh`.

## docs/README.md

- La tabla de “Fuentes de verdad” apunta la KB curada a `knowledge/dominios.json` y la aprendida a `knowledge/aprendido.json`; el runtime lee SQLite (`storage/conocimiento.py`) y los JSON son semilla/respaldo.
- La nota de alcance (§7) sigue diciendo que lo que “ya existe físicamente” son archivos JSON y tablas SQLite; la KB curada ya está desplegada como tablas SQLite (`docs/03` §3.2 lo reconoce).
- No incluye como fuentes de verdad nuevas a `ai/dominios.py`, `storage/dominios_aprendidos.py` ni los endpoints de dominios aprendidos.

## docs/01-diagrama-general-caso-sistema.md

- La tabla de excepciones dice que un fallo al registrar auditoría “no interrumpe la respuesta”; en `main.orientar` la auditoría se escribe dentro de la unidad de trabajo y cualquier fallo devuelve `503`.
- El flujo alternativo “Fallo del proveedor principal” dice que si todos fallan se devuelve `derivar`; en `_finalizar` el `except` devuelve `tipo_respuesta: "orientacion"` con un mensaje genérico. Solo `_cierre_general` devuelve `derivar`.
- CU-08 presenta la “búsqueda por similitud” como parte del flujo del cuestionario; `_cargar_contexto` usa memoria exacta por usuario/paciente y la similitud solo se expone por `GET /memoria/similares`.
- CU-16 dice que `POST /conocimiento` “añade ejemplos y palabras clave”; en realidad crea propuestas pendientes de aprobación.
- El orden del flujo principal resuelve al paciente antes de evaluar alarma; `_flujo_cuestionario` evalúa la alarma antes de resolver al paciente.

## docs/02-arquitectura-componente-inteligente.md

- C-05 declara la KB curada en `knowledge/dominios.json` y `knowledge/aprendido.json`; el runtime lee la KB activa desde SQLite.
- RNF-07 repite “KB en JSON” como decisión de mantenibilidad; la KB operativa es SQLite y los JSON son semilla.
- El inventario de componentes y el flujo no incluyen el aprendizaje automático de dominios (`ai/dominios.py`, `POST /dominios/{clave}/revertir`, `GET /dominios/aprendidos`).
- §2.5 describe el aprendizaje incremental solo como “propuestas revisables”; el código también crea y publica dominios completos automáticamente al cerrar el flujo general.

## docs/03-base-de-conocimiento-relacional.md

- §3.3 y §3.5.1 usan `PREGUNTA` y `EJEMPLO_APRENDIDO`; las tablas reales son `dominio_pregunta` y `dominio_ejemplo`.
- §3.5.1 marca la implementación de TAB-01 a TAB-09 como “JSON”/“arreglo JSON”; el plano 1 ya está en tablas SQLite.
- §3.4 dice que “SQLite no declara llaves foráneas”; `storage/schema.sql` y las migraciones sí declaran FK, `ON DELETE` e índices únicos.
- §3.9 presenta como “DDL actual” solo `sesiones`, `mensajes`, `auditoria` y `memorias`; omite `dominio*`, `consulta`, `turno`, `evidencia_turno`, `validacion`, `propuesta_conocimiento`, `auditoria_outbox`, las tablas sombra y columnas añadidas como `mensajes.consulta_id/turno_id` y `auditoria.consulta_id/turno_id/resultado/error_code/idempotency_key`.
- §3.6 describe columnas que no coinciden con el esquema real: `dominio` no tiene `orden` y sí `id`, `origen` y `confianza`; `dominio_palabra_clave` usa `dominio_id`, `valor` y `valor_normalizado`; `dominio_senal_alarma` usa `valor`; `dominio_especialidad` usa `nombre`, `nombre_normalizado` y `orden` (no `prioridad` ni `catalogo_id`); `dominio_prueba` usa `nombre` (no `prueba`); `dominio_ejemplo` usa `texto`, `texto_normalizado` y `creado_por` (no `frase`).
- §3.10 dice que el DDL es “una propuesta… no se ejecuta” y que “la versión actual lee los JSON directamente”; es falso: el esquema se ejecuta en `init_db` y el runtime lee SQLite.
- §3.13 RI-07 afirma que se conservan los últimos 50 ejemplos por dominio; `storage/conocimiento.agregar_ejemplo` no aplica ningún límite.
- §3.14 dice que la KB curada se edita en `dominios.json` y la aprendida en JSON; el runtime escribe en `dominio_ejemplo`/`dominio_palabra_clave`, y `POST /conocimiento` crea propuestas.
- §3.15 las consultas 1 y 4 usan `pregunta` y `ejemplo_aprendido`, que no existen con esos nombres.
- §3.16 dice que “se registra la consulta truncada”; `main.py` registra longitud y hash, y `auditoria.consulta` guarda el texto completo.
- §3.12 coincide con el seed de `knowledge/dominios.json` (4 dominios, 19 preguntas, 39 palabras, 31 señales, 5 especialidades, 11 pruebas, 12 asociaciones, 12 descartes, 4 ejemplos), pero no se puede contrastar con la KB runtime porque `storage/midi.db` no existe en esta copia.

## docs/05-plan-defensa.md

- “182 passed, 1 warning” no es verificable aquí; el conteo estático da 165 funciones `test_*` y 3 decoradores `parametrize`, y `SEGURIDAD_PROMPT.md` declara 165.
- “Documentación de diseño: `docs/01` a `docs/04`” está obsoleto: `docs/04` no existe.
- Dice que `docs/03` “ya describe las tablas desplegadas; no se presenta como propuesta”; `docs/03` §3.10 todavía se presenta como propuesta y §3.5.1 como JSON.
- Dice que `SEGURIDAD_PROMPT.md` se enlaza desde el README principal; `README.md` no contiene ese enlace.
- El estado Git (`stash@{0}`, rama `backup/guard-stash`, árbol staged) no es verificable: esta copia no tiene `.git`.
- “Faltan contratos para `context/php`, `scripts/` y `storage/migrations/`” sigue siendo cierto y es una tarea pendiente, no un drift resuelto.

## docs/06-backups-aaPanel.md

- §8 afirma que el componente corre como `root` bajo Supervisor (`chatbotfastapi`), mientras `docs/05` §5.2 dice que “ya corre como `www`” y el instalador crea una unidad `systemd` con `User=www`.
- El runbook mezcla dos gestores: §2 verifica con `systemctl status midi`, pero §5 detiene/arranca con `supervisorctl` y `chatbotfastapi`. Debe fijarse cuál aplica en el VPS.
- La afirmación de §3.1 de que se verificó que el bundle contiene `refs/stash` no es reproducible en esta copia porque no hay `.git` ni bundle.

## docs/07-justificacion-backups.md

- Las métricas “176 KB, 65 filas de auditoría, 131 mensajes, 17 sesiones” no se pueden reproducir: `storage/midi.db` no existe en esta copia. Además `design_draft.md` declara otras cifras (10 sesiones, 90 mensajes, 45 auditorías, 1 memoria).
- Dice que `.env` contiene claves reales (`OPENCODE_API_KEY`, `GEMINI_API_KEY`); no hay `.env` en el repositorio, solo `gemini.env`.
- La cifra de `.git` (0.53 MB) no es verificable porque no hay `.git`.
- Dice que los ejemplos aprendidos tienen un máximo de 50 por dominio; no hay tal límite en `storage/conocimiento.py`.
- Las cifras de “28 copias” y “menos de 30 MB” dependen de las métricas anteriores y quedan sin verificar.

## docs/08-auditoria-mantenimiento.md

- “Rama `main` sincronizada con `origin/main`” y “`git diff --check`: limpio” no son verificables: no hay `.git`.
- “182 passed, 1 warning” no es verificable en esta copia y contradice el `165` de `SEGURIDAD_PROMPT.md`.
- Las referencias de línea del script están desplazadas: H-06 cita líneas 127–193 (el bloque GPG está en 191–198), H-07 cita 195–276 (checksums/GFS están en 200–281) y H-08 cita 233–237 (el `rclone delete` está en 238–242).
- H-10 dice que el servicio corre como `www`, pero `docs/06` §8 documenta `user=root` para `chatbotfastapi`; la contradicción queda abierta.

## docs/09-plan-mantenimiento.md

- El plan solo contiene los registros M-001 a M-008 (PHP). `docs/08` §3.3 indica que faltan los registros MIDI M-009 a M-012, y no están incorporados.
- Las secciones `5.3.5 Cronograma operativo del primer trimestre` y `Referencias consultadas` están marcadas explícitamente como **Pendiente**; son tareas pendientes, no drift.
- No hay anexo MIDI (FastAPI, SQLite, `guard`/`alcance`, confianza, evidencia, validación) pese a que `docs/08` §3.2 lo recomienda.

## deploy/README.md

- Dice que el servicio escribe `knowledge/aprendido.json`; el runtime escribe en `storage/midi.db` y solo lee los JSON como semilla/respaldo.
- El ejemplo de `PHP_BASE_URL` dice que “ya NO lleva” el prefijo del proyecto, pero `config/settings.py` conserva el valor por defecto heredado `http://localhost/Sistema-del--CEM--JEHOVA-RAFA`; el contrato lo explica, pero el README no advertía que hay que sobrescribirlo.
- El unit `systemd` de ejemplo coincide con `deploy/install-midi-service.sh`; no hay drift ahí.

## design_draft.md

- §2.1 y §2.2 describen columnas que no existen o tienen otro nombre: `dominio.orden`; `dominio_especialidad.catalogo_id`; `dominio_prueba.valor`; `dominio_ejemplo.valor`; `consulta.iniciada_en` (real: `creada_en`); `turno` sin `texto`/`respuesta_json`; `evidencia_turno.mensaje_usuario_id`/`mensaje_asistente_id`; `turno_dominio_candidato.termino`/`polaridad`/`fuente`; `validacion.dominio_original_id`/`dominio_corregido_id`/`especialidad_original_id`/`especialidad_corregida_id`; `validacion_evento.estado` (real: `evento`); `propuesta_conocimiento.modelo`/`aprobado_en`/`aplicado_en`/`elemento_id`; `acceso_caso.usuario_id` (real: `actor_id`); `auditoria.evidencia_turno_id`.
- Los valores de `origen` del diseño (`curada`, `aprendida`, `correccion_medica`, `auto_legacy`) no coinciden con el `CHECK` real (`seed`, `aprendido`, `propuesta`).
- Los valores de `consulta.flujo` del diseño (`cuestionario`, `general`, `emergencia`, `otro`) no coinciden con el `CHECK` real (`general`, `cuestionario`).
- Los índices mínimos del diseño no existen: `evidencia_turno(revision_requerida, creado_en)`, `mensajes(consulta_id, turno_id)` y `auditoria(consulta_id, turno_id)`.
- Los nombres de migraciones del plan (`001_kb_por_tipo.sql`, `002_identidad_consulta_turno.sql`, `003_outbox.sql`, `004_normalizar_operativas.sql`) no coinciden con los archivos reales (`001_evidencia_y_outbox.sql`, `002_validaciones_propuestas.sql`, `003_normalizacion_operativa.sql`, `004_aprendizaje_dominios.sql`).
- La tabla `idempotencia` descrita en la migración `002` del diseño no existe en el esquema real.
- El diseño no incluye el aprendizaje automático de dominios que hoy implementa `ai/dominios.py`; solo describe propuestas revisables.
- Las cifras de la sección “The Problem” (10 sesiones, 90 mensajes, 45 auditorías, 1 memoria) no coinciden con `docs/07` y no se pueden verificar sin `storage/midi.db`.
- `POST /conocimiento` devuelve `{ok, dominio, pendiente, propuestas}`; el diseño documenta solo `{ok, dominio, pendiente}`.
- `consulta.estado` admite solo `abierta`/`cerrada`; el diseño menciona `expirada` y `legacy`.

## guia.md

- Dice “No permitas que un doctor registre” pacientes, pero no hay validación de rol en servidor para `registro_paciente`; `main.py` solo devuelve el borrador que produce el modelo. `SEGURIDAD_PROMPT.md` §9 reconoce que esa validación “debe” hacerse en servidor.
- Dice que el contexto puede incluir “citas de los últimos 6 meses”; `_cargar_contexto` solo carga controles y patologías. Las citas solo aparecen si el modelo invoca `mis_datos()`, que es otro camino.
- El resto del prompt coincide con `ai/comun.system_prompt`, `ai/alcance.py` y `ai/guard.py`.

## SEGURIDAD_PROMPT.md

- §12 declara `165 passed, 1 warning`; `docs/05` y `docs/08` declaran 182. No se puede verificar cuál es el conteo actual sin ejecutar `pytest`.
- La referencia `main.py:543` está desactualizada; la comprobación de `guard.detectar_ataque` está alrededor de `main.py:708`.
- §6.3 exige “Registrar/auditar cada llamada a herramientas”; el código solo registra un evento de auditoría por turno, no una traza por herramienta.
- §7.6 exige “Auditar cada bloqueo (motivo y patrón)”; `main.py` registra el motivo en el log, pero la fila de `auditoria` no tiene un campo dedicado al motivo/patrón del guard.
- §9 exige validar `registro_paciente` por rol en servidor; no está implementado.

## Tareas pendientes de ejecución

1. **Instalar o localizar Python** y ejecutar `python -m pytest -q` y `python -m compileall main.py ai config storage tools scripts`. En esta copia no existe `python`, `python3` ni `py`.
2. **Validar los scripts en Linux/VPS:** `bash -n scripts/backup_midi.sh` y `bash -n deploy/install-midi-service.sh`; aquí no hay Bash.
3. **Crear el entorno real:** falta `.env` y falta `.env.example`; sin ellos el instalador `deploy/install-midi-service.sh` aborta.
4. **Generar/verificar `storage/midi.db`:** ejecutar el seed (`python scripts/seed_kb.py` o arranque), comprobar `PRAGMA foreign_key_check` y recalcular las métricas de `docs/07`.
5. **Probar el backup real:** ejecutar `scripts/backup_midi.sh` en el VPS, confirmar la tarea de las 02:00 y hacer un simulacro de restauración con `PRAGMA integrity_check` y `PRAGMA foreign_key_check`.
6. **Confirmar el conteo de pruebas** y corregir la cifra en `SEGURIDAD_PROMPT.md` (165) o en `docs/05`/`docs/08` (182), según el resultado real.
7. **Crear los contratos EGM pendientes:** `context/php/EGM.md`, `scripts/EGM.md` y `storage/migrations/EGM.md` (hoy solo hay `README.md`).
8. **Alinear PHP y FastAPI:** agregar `peticion_id` al payload de `ControllerChat.php` y, si se quiere el flujo completo, implementar el endpoint PHP `guardarDesdeChatbot` para confirmar el borrador de paciente.
9. **Agregar validación de rol en servidor** para `registro_paciente` y, si se requiere, una traza de auditoría por herramienta.
10. **Completar `docs/09`:** cronograma `5.3.5`, referencias consultadas y anexo MIDI con M-009 a M-012.
11. **Restaurar o inicializar Git** si se va a defender el estado de rama, stash y `git diff --check`; esta copia no tiene `.git`.
12. **Actualizar la documentación** (cuando se autorice): `docs/03`, `storage/EGM.md`, `ai/EGM.md`, `EGM.md`, `docs/02`, `docs/README.md` y `design_draft.md` son los de mayor impacto.

## Correcciones aplicadas (2026-12-03)

- Actualizados: `EGM.md`, `ai/EGM.md`, `config/EGM.md`, `storage/EGM.md`, `tools/EGM.md`, `README.md`, `docs/README.md`, `docs/01`, `docs/02`, `docs/03`, `docs/05`, `docs/06`, `docs/07`, `docs/08`, `docs/09`, `deploy/README.md`, `design_draft.md`, `SEGURIDAD_PROMPT.md`, `REPASO.md` y `storage/migrations/README.md`.
- Creados: `context/php/EGM.md`, `scripts/EGM.md` y `storage/migrations/EGM.md`.
- Las afirmaciones que dependen de `pytest`, `bash`, `storage/midi.db` o `.git` quedaron marcadas como pendientes de verificación en el entorno real.
