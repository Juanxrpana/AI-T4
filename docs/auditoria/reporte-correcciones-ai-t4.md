# Reporte general de correcciones — AI-T4

**Fecha:** 2026-12-06
**Alcance:** solo el componente AI-T4 / MIDI. No incluye correcciones del repositorio CEMJR.
**Fuentes:**
- `CEMJR/docs/CORRECCIONES_PENDIENTES_AUDITORIA.md` (filas 37-44, 78-82 y 92).
- `AI-T4/docs/08-auditoria-mantenimiento.md` (H-01 a H-16).
- `AI-T4/docs/auditoria/consolidated_review_report.md` (C-01 a C-22, revisión Goldfish del 2026-12-06).
- Verificación directa del código y del VPS.

## Resumen

| Bloque | Correcciones | Estado |
| --- | ---: | --- |
| Seguridad | 4 | 2 abiertas, 2 por verificar en VPS |
| Verificación y operación | 4 | abiertas o parciales |
| Documentación | 6 | abiertas o parciales |
| Ya cerradas | 5 | sin acción, solo evidencia |

**Regla de cierre:** un hallazgo pasa a `Cerrado` solo con comando o prueba, fecha, entorno y resultado. Sin eso, el máximo es `Corregido en código`.

## Trazabilidad de fuentes

El cuadro no sale de `ITEM.docx`. Sale de estos documentos:

| Fuente | Qué contiene | ¿Aporta correcciones AI-T4? |
| --- | --- | --- |
| `CEMJR/docs/CORRECCIONES_PENDIENTES_AUDITORIA.md` | Checklist de trabajo del 2026-12-06, con ítems CEMJR y AI-T4 | Sí: H-03, H-04, H-05/H-09, H-10, H-11, H-14, H-15, AI-VAL, AI-DOCS |
| `AI-T4/docs/08-auditoria-mantenimiento.md` | Registro de auditoría propio de AI-T4, H-01 a H-16 | Sí: H-01 a H-16 |
| `AI-T4/docs/auditoria/consolidated_review_report.md` | Revisión Goldfish del registro anterior | Sí: C-01 a C-22 |
| `CEMJR/docs/correciones_auditoria.md` | Bitácora técnica de lo aplicado, sobre todo VPS y backups | Parcial: el cron MIDI y el destino `midi-crypt:midi/db` |
| `C:\Users\Juaner\Downloads\ITEM.docx` | Instrumentos originales de auditoría aplicados a CEMJR (01-05/11/2026) | **No: 0 ítems de AI-T4** |

### Qué es `ITEM.docx`

Contiene las planillas originales, no la lista de correcciones:

1. Auditoría de base de datos en hosting (CEMJR, `bd` y `segurity`).
2. Conexión sistema web - aplicación móvil (JWT, TLS, sesión).
3. Conexión WebSockets (React Native): todos los ítems son `NA`, no hay WebSocket.
4. Validación de respuestas del sistema: API móvil, pacientes, doctores, facturación, citas, control médico e inventario.

Revisé el texto completo: no menciona AI-T4, MIDI, FastAPI, chatbot, LLM ni asistente. Por eso ninguna de las 14 filas del cuadro maestro se puede citar como "viene de ITEM.docx". Lo que sí comparte —JWT, TLS, logs, validación de entradas— pertenece a CEMJR y ya está cubierto por los ítems `SEC-*` y `API-*` del checklist, fuera del alcance de AI-T4.

## Cuadro maestro

| ID | P | Bloque | Error | Dónde se acomoda | Corrección | Evidencia |
| --- | --- | --- | --- | --- | --- | --- |
| **S-01** | P0 | Backups | `.env` se archiva sin cifrar por defecto | `scripts/backup_midi.sh:46,138-141,191-197`; `.env` del VPS | `BACKUP_ENV=0` por defecto o abortar si `BACKUP_ENV=1` y no hay GPG | `tar` sin `.env`, o solo `config-*.tar.gz.gpg` |
| **S-02** | P0 | Identidad | HMAC sin anti-replay ni vínculo a método, ruta o cuerpo | `main.py:139-183,212-220`; `context/php/ControllerChat.php:37-58` | nonce/caché anti-replay; firmar método, ruta y cuerpo | segunda petición con los mismos headers → 401 |
| **S-03** | P0 | Identidad | Sesiones y conocimiento fuera de la firma | `main.py:1248-1269` (`/sesiones`); `main.py:1454-1496` (`/conocimiento`) | exigir identidad firmada y rol | sin firma → 401; rol no autorizado → 403 |
| **S-04** | P0 | Despliegue | Falta prueba HTTP firmada en el VPS | `.env` del VPS; `scripts/firma_headers.py` | ejecutar y guardar 401/403/200 | salida de los tres `curl` |
| **V-01** | P1 | Backups | Restauración completa no probada | `/www/backup/midi/db/`; `scripts/restaurar_kb.py`; `docs/06 §5` | restaurar un snapshot en staging | log + `integrity_check` + `foreign_key_check` |
| **V-02** | P1 | Operación | Supervisor corre como `root` | `deploy/install-midi-service.sh:18,57-58`; `.ini` de Supervisor | migrar el servicio a `www` | `status` mostrando usuario `www` |
| **V-03** | P1 | Pruebas | Sin CI ni smoke test | `.github/workflows/` no existe; `deploy/` | workflow con `pytest` y smoke de `/orientar` | pipeline verde |
| **V-04** | P1 | Métricas | H-14 cerrado sin comparación; métrica del detector | `docs/08:37`; `docs/evaluacion/resultados.md:22-24` | pasar a `Parcial` y etiquetar la métrica | tabla con muestra, método y comparación |
| **D-01** | P2 | Trazabilidad | La matriz omite H-11, H-15 y H-16 | `docs/08:38,112-121` | una fila por hallazgo con evidencia y estado | matriz completa |
| **D-02** | P2 | Estructura | `docs/08` y `docs/09` duplican registros e indicadores | `docs/08 §3.3, §3.4, §4`; `docs/09:348-364` | `08` auditoría; `09` plan vivo y puntero | un solo dueño por dato |
| **D-03** | P2 | Estado del documento | Dice que no hay `.git` y que el plan vive fuera; fecha vieja | `docs/08:4,12,39,43,95,126-127` | rama/commit reales; una sola afirmación del plan; fecha 2026-12-06 | commit `fd00121` y fecha |
| **D-04** | P2 | Alcance | CU-10 mezcla PHP y MIDI | `docs/01:275`; `docs/02` (cola de validación) | CU-10 como `MIDI (FastAPI)` | diagrama y texto coherentes |
| **D-05** | P2 | Documentación | Conteos y referencias antiguas | `SEGURIDAD_PROMPT.md:337`; `2026-11-29_DRIFT_REPORT.md`; `docs/05:14` | marcar históricos y unificar 268 | enlaces y conteo único |
| **D-06** | P2 | Claridad | Términos y referencias sin definir | `docs/08:24-39,62,68,77,84-88` | glosario breve o enlaces a `docs/02` | un lector nuevo entiende sin ayuda |

**Prioridad:** P0 = antes de la defensa o de exponer el servicio; P1 = verificación y operación; P2 = documentación.

**Ya cerradas, no tocar:** H-03 (código), H-04, H-08, AI-ROL, AI-TOOL, AI-CTX.

**Fuera de AI-T4:** AI-PAC pertenece a `ControllerApi` del repositorio PHP.

## 1. Seguridad (prioridad P0)

### 1.1. Cifrar el `.env` del backup o no incluirlo
- **ID auditoría:** H-06 (checklist fila 78; `docs/08` línea 29).
- **Estado real:** **abierto**. `BACKUP_ENV=1` por defecto y, sin `BACKUP_GPG_RECIPIENT`, el `.env` se guarda en un `.tar.gz` sin cifrar; el script solo registra un aviso (`scripts/backup_midi.sh:46,138-141,191-197`).
- **Corrección:**
  1. Poner `BACKUP_ENV=0` por defecto, o abortar si `BACKUP_ENV=1` y no hay destinatario GPG.
  2. Configurar `BACKUP_GPG_RECIPIENT` en el `.env` del VPS si se decide cifrar.
- **Archivos:** `scripts/backup_midi.sh`, `.env` del VPS, `docs/06`, `docs/10`.
- **Evidencia de cierre:** `tar -tzf config-*.tar.gz` no muestra `.env`, o muestra solo `config-*.tar.gz.gpg`; `gpg --list-keys` con la clave usada.

### 1.2. Endurecer la firma HMAC
- **ID auditoría:** H-03 (`docs/08` línea 26; C-10 del consolidado).
- **Estado real:** **corregido en código, con riesgo residual**. La firma cubre solo `id|rol|ts`; no vincula método, ruta ni cuerpo, y no tiene nonce. Dentro de la ventana de 300 s una cabecera capturada puede reutilizarse.
- **Corrección:**
  1. Añadir nonce o caché anti-replay en `_identidad_firmada`.
  2. Firmar `metodo|ruta|cuerpo|id|rol|ts` o, como mínimo, método y ruta.
  3. Fallar al arrancar si `IDENTITY_SECRET` está vacío.
  4. Documentar que `REQUIERE_FIRMA_IDENTIDAD=false` deja `/orientar` sin firma.
- **Archivos:** `main.py`, `config/settings.py`, `context/php/ControllerChat.php`, `tests/test_identidad_firma.py`.
- **Evidencia de cierre:** pruebas de replay (segunda petición con los mismos headers → 401) y de firma válida en `/orientar` con `REQUIERE_FIRMA_IDENTIDAD=true`.

### 1.3. Incluir `/sesiones` y `/conocimiento` en la frontera de identidad
- **ID auditoría:** C-11 del consolidado; no figuraba en el checklist.
- **Estado real:** **abierto**. `GET/DELETE /sesiones/{id}` solo exigen API key y exponen o borran historial clínico (`main.py:1248-1269`). `POST /conocimiento` usa `X-Usuario-Id` sin firma como `generado_por` (`main.py:1466`).
- **Corrección:**
  1. Exigir `_identidad_firmada_obligatoria` y rol autorizado para leer o borrar sesiones.
  2. Usar el actor firmado en `generado_por`; rechazar identidad sin firma.
- **Archivos:** `main.py`, `tests/test_api.py`, `tests/test_identidad_firma.py`.
- **Evidencia de cierre:** sin firma → 401; rol no autorizado → 403; firma válida → 200/204.

### 1.4. Verificar el despliegue de H-03/H-04 en el VPS
- **ID auditoría:** H-03 y H-04 (checklist filas 37-38).
- **Estado real:** **código y pruebas locales cerrados**; el responsable confirmó `IDENTITY_SECRET` y `REQUIERE_FIRMA_IDENTIDAD=true` en el VPS, pero falta la prueba HTTP firmada.
- **Corrección:** ejecutar la verificación y guardar la salida.
- **Evidencia de cierre:**
  ```bash
  curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/auditoria -H "X-API-Key: $API_KEY"
  # esperado: 401
  curl -s http://127.0.0.1:8000/auditoria -H "X-API-Key: $API_KEY" $(python3 scripts/firma_headers.py 10 10)
  # esperado: 200
  curl -s http://127.0.0.1:8000/auditoria -H "X-API-Key: $API_KEY" $(python3 scripts/firma_headers.py 1 1)
  # esperado: 403
  ```

## 2. Verificación y operación (prioridad P1)

### 2.1. Cerrar backup y restauración
- **ID auditoría:** H-05/H-09 (checklist fila 39; `docs/08` líneas 28 y 32).
- **Estado real:** **parcial**. Existen backups `midi-*.db.gz` en `/www/backup/midi/db/` hasta el 2026-12-06 11:01. El 2026-12-06 se restauraron solo las tablas de la KB en la base activa; no se ha hecho una restauración completa del snapshot.
- **Corrección:**
  1. Confirmar que el cron de las 02:00 está activo y revisar el log.
  2. Restaurar un snapshot completo en una base de staging, no en producción.
  3. Ejecutar `PRAGMA integrity_check` y `PRAGMA foreign_key_check`.
- **Archivos:** `scripts/backup_midi.sh`, `scripts/restaurar_kb.py`, `docs/06`, `docs/10`.
- **Evidencia de cierre:** `backup.log` con la ejecución de las 02:00 y salida de la restauración en staging.

### 2.2. Dejar de ejecutar Supervisor como root
- **ID auditoría:** H-10 (checklist fila 40; `docs/08` línea 33).
- **Estado real:** **parcial**. El instalador `deploy/install-midi-service.sh` usa `www`, pero el VPS sigue con Supervisor y `user=root`.
- **Corrección:** elegir Supervisor o systemd; crear el usuario `www` con permisos sobre `storage/` y `.env`; migrar el servicio y retirar root.
- **Evidencia de cierre:** `supervisorctl status` o `systemctl status` mostrando el usuario `www`; lectura/escritura de `storage/midi.db` funcionando.

### 2.3. Añadir CI mínimo y smoke test
- **ID auditoría:** H-11 (checklist fila 79; `docs/08` línea 34).
- **Estado real:** **abierto**. Hay 268 pruebas en verde, pero no hay `.github/workflows` ni prueba contra PHP/proveedor real.
- **Corrección:**
  1. Workflow que ejecute `python -m pytest -q` en cada push.
  2. Smoke test de `/orientar` y `/salud` en staging.
- **Archivos:** `.github/workflows/tests.yml`, `deploy/`.
- **Evidencia de cierre:** pipeline verde y documento con el smoke test ejecutado.

### 2.4. Recalibrar H-14
- **ID auditoría:** H-14 (checklist fila 80; `docs/08` línea 37).
- **Estado real:** **sobrecerrado**. `docs/evaluacion/resultados.md` mide el detector determinista con 52 casos de dominio y 15 de seguridad; no hay comparación antes/después ni casos reales. La latencia p50/p95 es del detector, no de `/orientar`.
- **Corrección:** cambiar el estado a `Parcial`; etiquetar la métrica como "detector determinista, 52 casos, sin LLM"; añadir comparación o retirar la afirmación.
- **Archivos:** `docs/08`, `docs/evaluacion/resultados.md`, `docs/14`.
- **Evidencia de cierre:** tabla con alcance, muestra, método y comparación.

## 3. Documentación (prioridad P2)

### 3.1. Completar la matriz de trazabilidad
- **ID auditoría:** H-15 (checklist fila 81; `docs/08` línea 38 y §5).
- **Estado real:** **parcial**. §5 omite H-11, H-15 y H-16, agrupa hallazgos y no registra fecha, entorno ni responsable.
- **Corrección:** una fila por hallazgo con acción, evidencia, fecha, entorno y estado; o rebajar la afirmación de "matriz completa".
- **Archivos:** `docs/08`.

### 3.2. Separar registro de auditoría y plan de mantenimiento
- **ID auditoría:** C-02 del consolidado.
- **Estado real:** **abierto**. `docs/08` y `docs/09` duplican M-009..M-012, indicadores y capacitación, y ya divergen (M-010 con `001-003` frente a `dominios.py` y migración 004).
- **Corrección:** `docs/08` queda como registro de hallazgos y evidencia; `docs/09` como plan vivo. Eliminar de `docs/08` §3.3, §3.4 y §4; dejar un puntero a `docs/09`. Una sola taxonomía de estados.
- **Archivos:** `docs/08`, `docs/09`.

### 3.3. Corregir datos de estado del documento
- **ID auditoría:** C-08 y C-09 del consolidado.
- **Estado real:** **abierto**.
  - Dice que el plan vive fuera del repositorio, pero `docs/09` existe y está versionado.
  - Dice que no hay `.git`, pero el workspace está en `main`, commit `fd00121`.
  - "Actualizado: 2026-12-03" es anterior a cierres del 2026-12-06.
- **Corrección:** una sola afirmación verificable sobre el plan; indicar rama y commit; actualizar la fecha.
- **Archivos:** `docs/08`, `docs/05`.

### 3.4. Corregir la referencia a la cola de validación
- **ID auditoría:** AI-VAL (checklist fila 43).
- **Estado real:** **parcial**. La cola existe en FastAPI (`/validaciones`, tomar, decidir) con `_usuario_validacion`, pero `docs/01` presenta CU-10 con actor "Usuario, PHP, MIDI" y no aclara que el endpoint es de FastAPI. CEMJR eliminó su UI de `Validaciones`.
- **Corrección:** en `docs/01` y `docs/02`, dejar CU-10 como `MIDI (FastAPI)` y retirar la referencia a una UI PHP inexistente; definir que la revisión la hace el superusuario.
- **Archivos:** `docs/01-diagrama-general-caso-sistema.md`, `docs/02-arquitectura-componente-inteligente.md`.

### 3.5. Unificar conteos y referencias antiguas
- **ID auditoría:** AI-DOCS (checklist fila 92).
- **Estado real:** **parcial**. `docs/08`, `docs/05` y `SEGURIDAD_PROMPT` ya dicen 268 pruebas; faltan los drift reports históricos y revisar referencias de línea.
- **Corrección:** marcar los drift reports como históricos y revisar enlaces y conteos.
- **Archivos:** `2026-11-29_DRIFT_REPORT.md`, `2026-12-03_DRIFT_REPORT.md`, `SEGURIDAD_PROMPT.md`, `docs/05`.

### 3.6. Hacer el documento autónomo
- **ID auditoría:** C-13 del consolidado.
- **Estado real:** **abierto**. MIDI no se define; `dominio`, `consulta`, `turno`, `evidencia_turno`, "bandas de confianza", `fallback`/`degradado`, GFS y el modelo H-03/H-04 se usan sin glosa ni enlace.
- **Corrección:** añadir un glosario breve o enlazar `docs/02` y las secciones correspondientes; convertir las referencias en code spans a enlaces.
- **Archivos:** `docs/08`.

## 4. Ya cerradas (no volver a corregir)

| ID | Evidencia |
| --- | --- |
| H-03 | `_identidad_firmada`, `_usuario_validacion`, `_exigir_rol`; pruebas 401/403/200 |
| H-04 | `/auditoria` exige firma y rol 10/superadmin |
| H-08 | Borrado remoto por carpeta y patrón; `checksums-*` acotado por patrón |
| AI-ROL | Borrador descartado si el rol no está en `ROLES_REGISTRO` |
| AI-TOOL | `tools_usadas` por turno en auditoría |
| AI-CTX | `ControllerChat.php` envía `peticion_id` |

**Fuera de alcance de AI-T4:** AI-PAC (propiedad de paciente en `ControllerApi`) pertenece al repositorio PHP. No aplicar desde AI-T4.

## 5. Orden recomendado

1. H-06 (`.env` sin cifrar).
2. C-10 y C-11 (anti-replay y endpoints clínicos).
3. Verificación HTTP de H-03/H-04 en el VPS.
4. H-05/H-09 (restauración completa en staging).
5. H-10 (usuario `www`) y H-11 (CI).
6. H-14, H-15 y separación `docs/08`/`docs/09`.
7. AI-VAL, AI-DOCS y limpieza editorial.

## 6. Criterio de evidencia

Cada corrección debe registrar:

| Campo | Ejemplo |
| --- | --- |
| Hallazgo | H-06 |
| Cambio | `BACKUP_ENV=0` por defecto |
| Archivo y commit | `scripts/backup_midi.sh`, `main@fd00121` |
| Comando | `bash scripts/backup_midi.sh` |
| Resultado | `config-*.tar.gz` sin `.env` |
| Entorno y fecha | VPS, 2026-12-06 |
| Responsable | nombre |

Sin estos campos, el hallazgo queda en `Corregido en código`, no en `Cerrado`.

## Cierre 1.1 y 2.1 (2026-12-07)

### 1.1 Validador de KB + procedencia
- **Cambio:** `dominio.curador` (migración 005) y `scripts/validar_kb.py`.
- **Cobertura:** dominios sin preguntas/palabras, duplicados normalizados, vacíos, huérfanos, origen/curador y dominios aprendidos sin auditoría.
- **Evidencia:** `tests/test_validar_kb.py`; salida de `venv/bin/python3 scripts/validar_kb.py --db storage/midi.db`.
- **Documentación:** `docs/12-dataset-kb.md` (procedencia y validador).

### 2.1 Split ajuste/prueba
- **Cambio:** `split` (`ajuste`/`prueba`) en `tests/evaluacion/casos.json`; 36 casos de ajuste y 16 reservados.
- **Evaluador:** `scripts/evaluar_componente.py` reporta métricas de ajuste y de prueba; las de cierre usan solo el conjunto reservado.
- **Resultado local (2026-12-07):** ajuste accuracy/F1 1,00; reservado accuracy/F1 0,88.
- **Evidencia:** `tests/test_split_casos.py`, `tests/test_evaluacion.py` y `docs/evaluacion/resultados.md`.
- **Estado:** corregido en código; pendiente de ejecutar el evaluador en el VPS con la KB de producción.