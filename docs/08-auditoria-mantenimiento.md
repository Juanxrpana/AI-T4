# Auditoría, hallazgos y mantenimiento

* **Autor:** Juanxrpana
* **Fecha:** 2026-11-29 · **Actualizado:** 2026-12-03
* **Alcance:** componente MIDI, seguridad de alcance, documentación, backups, pruebas y operación.
* **Método:** revisión de código, ejecución de `pytest` cuando el entorno lo permite, contraste con `metodologia.md`, `docs/05`, `docs/06`, `docs/07` y revisión estática de `scripts/backup_midi.sh`.

## 1. Estado general

| Elemento | Resultado |
|---|---|
| Repositorio | Esta copia no incluye `.git`; confirmar rama y estado en el repositorio de trabajo. |
| Pruebas | `268 passed, 1 warning` con `pytest -q` (2026-12-06); reejecutar en el VPS antes de la defensa. |
| Seguridad | `ai/alcance.py` + `ai/guard.py`; ataques con `fuera_de_alcance`, temas benignos con `aclaracion` |
| Base de conocimiento | SQLite con tablas separadas por tipo y FK a `dominio` |
| Evidencia | `consulta`, `turno`, `evidencia_turno`, candidatos y validaciones |
| Backups | Script y runbook listos; falta confirmar ejecución de las 02:00 y restauración |
| Documentación | Enlaces corregidos; contratos de `context/php`, `scripts/` y `storage/migrations/` creados y enlazados |

## 2. Hallazgos

| ID | Módulo | Hallazgo | Evidencia | Severidad | Estado |
|---|---|---|---|---|---|
| **H-01** | Seguridad | El prompt podía ignorarse y el modelo podía filtrar razonamiento, código o instrucciones internas. | `ai/guard.py`, `ai/alcance.py`, `tests/test_guard.py`, `tests/test_guard_api.py` | Alta | **Resuelto**: dos capas y saneado final. |
| **H-02** | Seguridad | El rechazo de seguridad y el tema benigno se mezclaban en un solo tipo de respuesta. | `main.py:_respuesta_alcance`, `guard.detectar_ataque`, `guard.detectar_benigno`, `guia.md` | Media | **Resuelto**: `fuera_de_alcance` vs `aclaracion`. |
| **H-03** | Seguridad | La cola de validación confía en `X-Usuario-Rol`; no hay token firmado ni validación criptográfica del actor. | `main.py:_identidad_firmada`, `_usuario_validacion`, `_exigir_rol`, `ControllerChat::identidadHeadersIA` | Alta | **Resuelto (código, 2026-12-06)**: los endpoints privilegiados exigen firma HMAC obligatoria; ya no aceptan headers sin firmar. PHP firma `id\|rol\|ts` con HMAC-SHA256 y FastAPI la verifica con ventana de 300 s. Pendiente en VPS: desplegar el mismo `IDENTITY_SECRET` en PHP y FastAPI. |
| **H-04** | Auditoría | `GET /auditoria` se protege solo con API key, no por rol. | `main.py:ver_auditoria`, `_exigir_rol` | Media | **Resuelto (código, 2026-12-06)**: `/auditoria` exige firma HMAC y rol 10/superadmin; sin firma responde 401 y con rol no autorizado 403. |
| **H-05** | Backups | El script no fue probado en el VPS; la ejecución de 02:00 está pendiente. | `scripts/backup_midi.sh`, `docs/06` | Alta | **En verificación**. |
| **H-06** | Backups | Si no se define `BACKUP_GPG_RECIPIENT`, el `.env` queda dentro de un tar sin cifrar. | `scripts/backup_midi.sh` | Alta | **Resuelto (código)**: soporta `BACKUP_GPG_RECIPIENT` y `BACKUP_ENV=0`. Falta elegir y configurar una de las dos opciones en el VPS. |
| **H-07** | Backups | Las copias semanales y mensuales no incluyen el archivo de checksums; la copia remota solo replica artefactos diarios. | `scripts/backup_midi.sh` | Media | **Parcial (2026-12-06)**: GFS ya enlaza también `checksums-*.sha256`. La copia remota sigue siendo solo diaria (decisión documentada). |
| **H-08** | Backups | `rclone delete` borra todo lo viejo bajo el prefijo remoto; si el prefijo no es exclusivo, puede borrar otros datos. | `scripts/backup_midi.sh` | Media | **Resuelto (código, 2026-12-06)**: el borrado se hace por carpeta y patrón (`midi-*`, `project-*`, `config-*`, `repo-*`, `checksums-*`); ya no toca `cemjr_*` ni otros datos del remoto. |
| **H-09** | Restauración | No hay evidencia de restauración real; el runbook existe, pero no se ejecutó. | `docs/06` sección 5 | Alta | **Abierto**: simulacro en staging y registro. |
| **H-10** | Operación | El instalador `systemd` usa `User=www`, pero el VPS actual corre `chatbotfastapi` bajo Supervisor con `user=root`; no hay runbook de SSH/sudo para dejar de usar root. | `deploy/install-midi-service.sh`, `docs/06` sección 8 | Alta | **Parcial (2026-12-06)**: instalador y unidad ya usan `www`; falta migrar el VPS y retirar la ejecución como root. |
| **H-11** | Pruebas | 268 pruebas pasan, pero no hay CI ni prueba contra PHP/proveedores reales. | `pytest -q`; ausencia de `.github/workflows` | Media | **Abierto**: CI mínimo y smoke test en staging. |
| **H-12** | Documentación | Faltaban contratos `EGM.md` para `context/php`, `scripts/` y `storage/migrations/`. | `docs/05` sección 2.2 | Media | **Resuelto**: contratos creados y enlazados desde el blueprint raíz. |
| **H-13** | Documentación | `REPASO.md` decía 32 pruebas y describía una arquitectura anterior. | `REPASO.md` | Media | **Resuelto**: marcado como histórico y enlazado a la fuente de verdad. |
| **H-14** | Demo | No hay guion de demo, casos reales, línea base de precisión/latencia ni comparación antes/después. | `docs/05` bloque 3 | Alta | **Resuelto (2026-12-06)**: línea base en `docs/evaluacion/resultados.md` (accuracy 0,96; F1 macro 0,965; latencia p50 1,19 ms / p95 3,59 ms) y guion en `docs/14`. |
| **H-15** | Auditoría | No hay informe de auditoría formal ni matriz hallazgo → solución → evidencia. | Este documento | Alta | **En curso (2026-12-06)**: matriz completa en este documento; faltan los cierres firmados de los hallazgos abiertos. |
| **H-16** | Mantenimiento | El plan del compañero está fuera del repositorio y cubre el sistema PHP; no incluye los hallazgos MIDI. | `PLAN DE MANTENIMIENTO DEL PROYECTO.docx`; sección 3 de este documento | Media | **Contrastado**: ver brechas y registros M-009 a M-012. |

## 3. Contraste con el plan de mantenimiento del compañero

El plan consolidado ya está versionado en [`09-plan-mantenimiento.md`](./09-plan-mantenimiento.md). Revisé los dos `.docx`: el segundo es el consolidado y el primero es una versión previa más corta. El plan cubre el sistema completo (PHP, Apache, MariaDB, `bd`, `segurity`, facturación, inventario, imágenes, recuperación de contraseña e integración). Es una buena base para la política institucional y ya incluye tipos de mantenimiento, metodología, actividades, cronograma, capacitación, registros M-001 a M-008, backlog INV/R-I, indicadores y limitaciones.

### 3.1 Lo que ya está bien cubierto

- Tipos de mantenimiento preventivo, correctivo, adaptativo, perfectivo y predictivo.
- Metodología de ocho pasos: registro, clasificación, reproducción, análisis, aprobación, implementación, despliegue y cierre.
- Actividades de respaldo, restauración, bitácora, permisos, regresión, dependencias, seguridad y documentación.
- Capacitación en cinco temas, con dos jornadas y 8 horas.
- Registros M-001 a M-008 para seguridad PHP, respaldos, hash de IDs, facturación, imágenes, contraseña, inventario y rutas/CSRF.
- Backlog de defectos INV-01 a R-I02 y limitaciones explícitas.
- Indicadores de incidentes, tiempos, respaldos, restauración, defectos, cobertura, asistencia y disponibilidad.

### 3.2 Brechas y ajustes para MIDI

| Tema | Plan del compañero | Ajuste necesario |
|---|---|---|
| Alcance | Cubre PHP/MariaDB y el sistema completo. | Añadir un anexo MIDI (FastAPI, SQLite, `guard`/`alcance`, confianza, evidencia, validación). |
| Respaldos | Habla de copias completas, diferenciales e incrementales para PHP/MariaDB. | Aclarar que SQLite en MIDI usa copia completa con `sqlite3 .backup`; no hay incremental nativo. |
| Automatización | No nombra `scripts/backup_midi.sh`, aaPanel ni GPG. | Añadir la tarea de aaPanel, el script y el cifrado del `.env`. |
| Restauración | Reconoce que no hay restauración completa verificada. | Añadir simulacro MIDI con `PRAGMA integrity_check` y `foreign_key_check`. |
| Seguridad | M-001 es PHP. | Añadir M-009 para `ai/guard.py`/`ai/alcance.py` y las pruebas de ataque/benigno. |
| Identidad | M-003 es Hashids de PHP. | Añadir H-03/H-04: rol firmado y `GET /auditoria` con rol. |
| Backlog | INV/R-I son de facturación, inventario y proveedores. | Añadir H-03, H-04, H-06, H-07, H-08, H-12, H-13 y H-14 al backlog MIDI. |
| Capacitación | Cinco talleres generales. | Añadir un módulo MIDI: alcance, límites, no diagnóstico, validación y cola del super usuario. |
| Registros | M-001 a M-008 son PHP. | Añadir M-009 a M-012 para seguridad MIDI, evidencia/confianza, backups y documentación. |
| Indicadores | Indicadores generales. | Añadir métricas MIDI: bloqueos de guard, bandas de confianza, cola pendiente, correcciones, propuestas, fallback y latencia. |
| Cronograma | `5.3.5` dice `FALTA`. | Completar el primer trimestre con las tareas MIDI y las fechas de diciembre. |
| Referencias | `Referencias consultadas` dice `FALTA`. | Completar las referencias o retirar la sección. |

### 3.3 Registros MIDI que faltan en el plan

| Código | Tipo | Contenido | Evidencia |
|---|---|---|---|
| **M-009** | Correctivo/preventivo de seguridad | Dos capas `alcance`/`guard`, rechazo estándar, saneado de salida y pruebas adversarias. | `tests/test_guard.py`, `tests/test_guard_api.py`, `tests/test_alcance.py`; 268 pruebas. |
| **M-010** | Preventivo/perfectivo | Evidencia por `consulta`/`turno`, confianza con componentes, validación opcional y propuestas. | `storage/migrations/001-003`, `tests/test_evidencia_turno.py`, `tests/test_validaciones.py`. |
| **M-011** | Preventivo | Backup SQLite con `.backup`, checksums, GFS y copia remota; restauración pendiente. | `scripts/backup_midi.sh`, `docs/06`, ejecución 02:00. |
| **M-012** | Perfectivo | Corrección de enlaces, contratos `EGM.md`, `docs/02` y drift report. | `2026-11-29_DRIFT_REPORT.md`, `docs/08`. |

### 3.4 Indicadores MIDI que conviene añadir

- Porcentaje de consultas bloqueadas por `guard` y por `alcance`, separadas por motivo.
- Distribución de bandas de confianza y porcentaje de casos enviados a revisión.
- Cola pendiente, edad del caso más antiguo y tiempo hasta la decisión.
- Tasa de correcciones por motivo y dominio; propuestas aprobadas, rechazadas y pendientes.
- Porcentaje de respuestas con `fallback` o `degradado`.
- Latencia de `/orientar` por etapa y porcentaje de turnos con evidencia completa.

### 3.5 Observaciones sobre el documento

- El primer `.docx` tiene un rótulo “Cuadro N.° 55. Cronograma del Plan de Capacitación en facturación” dentro de un párrafo; parece un error de copia. El segundo está mejor estructurado.
- El segundo deja `5.3.5` y `Referencias consultadas` como `FALTA`; eso no se puede presentar como cerrado.
- El plan es del sistema PHP; no debe usarse para afirmar que MIDI tiene respaldos diferenciales ni PHPUnit. MIDI usa SQLite y `pytest`.
- Si el plan se va a defender, conviene convertirlo a Markdown y versionarlo en `docs/09-plan-mantenimiento.md`; ahora vive fuera del repositorio.

## 4. Capacitación

| Audiencia | Tema | Evidencia |
|---|---|---|
| Todos | Introducción, seguridad y acceso; confidencialidad y credenciales | Guía rápida + lista de asistencia |
| Recepción | Operación clínica: pacientes, citas, control médico y derivación | Guion de demo + lista de verificación |
| Administración | Operación administrativa: servicios, insumos, facturación y reportes | Casos de prueba con datos sintéticos |
| Administrador / super usuario | Cola de validación MIDI, límites del asistente, corrección sin publicar y aprobación de propuestas | Manual de la cola + prueba de rol |
| Operaciones | Backup, restauración, logs, `/salud`, reinicio del servicio y cifrado del `.env` | Runbook 06 + simulacro |
| Equipo técnico | `guard`/`alcance`, confianza, evidencia, migraciones y `pytest` | `docs/02`, `ai/EGM.md`, `storage/EGM.md` |

El plan del compañero propone 8 horas en dos jornadas (diciembre de 2026, por confirmar). El módulo MIDI debe insertarse en la jornada 2, dentro de “Administración y continuidad”, con una demostración de la cola y un caso de ataque/benigno.

## 5. Trazabilidad

| Hallazgo | Acción de mantenimiento | Capacitación | Evidencia |
|---|---|---|---|
| H-01/H-02 | Conservar guard/alcance y pruebas | Equipo técnico | 268 pruebas; casos de ataque/benigno |
| H-03/H-04 | Rol firmado y auditoría por rol | Administración | Prueba 403/200 |
| H-05/H-09 | Backup y restauración | Operaciones | Log 02:00; restauración staging |
| H-06/H-07/H-08 | Cifrado, checksums y prefijo remoto | Operaciones | `sha256sum -c`; rclone |
| H-10 | Usuario no root | Operaciones | Runbook; `systemctl status` |
| H-12/H-13 | Contratos y `REPASO` | Equipo técnico | `EGM.md`; contratos nuevos; `REPASO` histórico |
| H-14 | Demo y métricas | Recepción/equipo | Guion; tabla de latencia |

## 6. Verificación

- `python -m pytest -q`: 268 passed, 1 warning reportados; reejecutar en el VPS.
- Enlaces relativos de `README.md`, `docs/README.md`, `docs/01`, `docs/02`, `docs/05`, `docs/08`, `docs/09` y `SEGURIDAD_PROMPT.md`: sin roturas.
- `git diff --check`: no verificable en esta copia porque no hay `.git`.
- Pendiente: ejecución real de backup 02:00, restauración, prueba de humo contra PHP y proveedor real.
