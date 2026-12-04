# Plan de defensa — chequeo con EGM Bootstrap

* **Autor:** Juanxrpana
* **Fecha:** 2026-11-28 · **Actualizado:** 2026-12-03
* **Alcance:** inventario del repositorio, contratos `EGM.md` existentes, documentación de diseño y checklist de defensa de los bloques 2 y 3.
* **Método:** BFS de directorios, lectura de contratos y documentos, ejecución de pruebas cuando el entorno lo permite. No se modificó código.

## 1. Estado del repositorio

| Elemento | Resultado |
|---|---|
| Directorios inventariados | 11 directorios de primer nivel |
| Directorios con código | `ai`, `config`, `context/php`, `deploy`, `scripts`, `storage`, `tools` y la raíz |
| Pruebas ejecutadas | `256 passed, 1 warning` reportadas con `pytest -q`; no reejecutadas en esta copia porque no hay Python. Reejecutar antes de la defensa. |
| Contratos `EGM.md` | Existen en raíz, `ai`, `config`, `storage`, `storage/migrations`, `tools`, `deploy`, `scripts` y `context/php`. |
| Estado Git | Esta copia no incluye `.git`; el estado de ramas, stash y staging debe confirmarse en el repositorio de trabajo. |
| Documentación de diseño | `docs/01`, `docs/02`, `docs/03`, `docs/05`, `docs/06`, `docs/07`, `docs/08`, `docs/09`; `EGM.md`, `metodologia.md`, `REPASO.md`, `SEGURIDAD_PROMPT.md`. `docs/04` ya no existe. |

## 2. Contradicciones que hay que resolver antes de la defensa

### 2.1 Modelo relacional: tablas separadas por tipo

`storage/schema.sql` implementa `dominio` con tablas separadas por tipo (`dominio_palabra_clave`, `dominio_senal_alarma`, `dominio_pregunta`, `dominio_especialidad`, `dominio_prueba`, `dominio_asociacion`, `dominio_descartar`, `dominio_ejemplo`). Esa es la decisión vigente y coincide con `design_draft.md` y `docs/03`; la idea de una sola tabla `dominio_elemento` quedó descartada. No hay contradicción pendiente en este punto.

### 2.2 Contratos `EGM.md`

`EGM.md`, `ai/EGM.md` y `storage/EGM.md` documentan la seguridad, la evidencia, la confianza y las migraciones. También existen los contratos `context/php/EGM.md`, `scripts/EGM.md` y `storage/migrations/EGM.md`, enlazados desde el blueprint raíz.

### 2.3 Documentación de presentación

- `docs/02-arquitectura-componente-inteligente.md` ya incluye `ai/guard.py`, `ai/alcance.py`, la nota de seguridad y el aprendizaje en SQLite.
- `docs/03-base-de-conocimiento-relacional.md` ya describe las tablas desplegadas en SQLite, los nombres reales (`dominio_pregunta`, `dominio_ejemplo`) y las migraciones `001`–`004`; ya no presenta la KB como una propuesta JSON.
- `REPASO.md` quedó marcado como documento histórico; conserva el conteo antiguo de 32 pruebas. El conteo reportado actual es 256; reejecutar `python -m pytest -q` antes de la defensa.
- `SEGURIDAD_PROMPT.md` está en la raíz y está enlazado desde el README principal y desde el índice de documentación.

## 3. Checklist Bloque 2 — Desarrollo técnico

| # | Tarea | Estado | Evidencia o falta |
|---:|---|---|---|
| 1 | Resumen ejecutivo de logros técnicos del Trayecto 4 | Parcial | `REPASO.md` y `EGM.md` tienen estado y cambios; falta un resumen ejecutivo único. |
| 2 | Estudiar capítulos IV, V, VI y VII | Externo | No es un artefacto del repositorio; no se puede verificar aquí. |
| 3 | Dominar técnica, algoritmo, métricas y estrategias | Parcial | `docs/02`, `docs/03`, `ai/EGM.md` y pruebas; falta una guía consolidada. |
| 4 | Explicar la guía algorítmica: problema, estrategia, datos, métricas, respuesta, razonamiento y aprendizaje | Parcial | Hay piezas en `docs/02`, `docs/03`, `design_draft.md` y `ai/EGM.md`; falta un documento único de guía algorítmica. |
| 5 | Describir metodología, pruebas ejecutadas y hallazgos | Parcial | `metodologia.md` describe el plan; `pytest` reporta 256 pruebas en verde (reejecutar); falta el informe de hallazgos. |
| 6 | Hallazgos de auditoría y cómo se solventó cada uno | Parcial | [`08-auditoria-mantenimiento.md`](./08-auditoria-mantenimiento.md) inicia la matriz hallazgo → solución → evidencia; falta cerrar los pendientes. |
| 7 | Completar auditoría general del sistema y del componente | Parcial | `docs/08` contiene la auditoría MIDI; falta integrar la auditoría PHP del plan del compañero. |
| 8 | Plan de mantenimiento vinculado a hallazgos | Parcial | Plan consolidado en [`09-plan-mantenimiento.md`](./09-plan-mantenimiento.md); contraste y registros MIDI M-009 a M-012 en [`08-auditoria-mantenimiento.md`](./08-auditoria-mantenimiento.md). |
| 9 | Acciones preventivas, correctivas, evaluativas y adaptativas con evidencias | Parcial | Acciones y evidencias en `docs/08`; falta alinearlas con el plan institucional. |
| 10 | Cronograma de capacitación para usuarios y administradores | Parcial | Plan del compañero con 8 horas en diciembre; módulo MIDI pendiente de insertar. |
| 11 | Trazabilidad hallazgos → mantenimiento → capacitación | Parcial | Matriz inicial en `docs/08`; falta integrar los códigos M-001 a M-008 del plan externo. |
| 12 | Arquitectura final e integración de módulos, BD, seguridad y componente | Parcial | `docs/01` a `docs/03` y `EGM.md`; `docs/04` ya no existe y se retiró del paquete. |
| 13 | Backups automáticos y restauración en el VPS | Parcial | Runbook en [`06-backups-aaPanel.md`](./06-backups-aaPanel.md) y justificación en [`07-justificacion-backups.md`](./07-justificacion-backups.md); `scripts/backup_midi.sh` listo, falta subirlo al VPS, programar la tarea y probar la restauración. |
| 14 | Cambiar root por un usuario con menos privilegios | Parcial | `deploy/README.md` usa `RUN_USER=www` para el servicio, pero el instalador exige root y no hay runbook de SSH, sudo ni hardening; ver [`06-backups-aaPanel.md`](./06-backups-aaPanel.md), sección 8. |

## 4. Checklist Bloque 3 — Demostración práctica

| # | Tarea | Estado | Evidencia o falta |
|---:|---|---|---|
| 1 | Recorrido en tiempo real por los módulos principales | Falta | No hay guion de recorrido ni orden de módulos. |
| 2 | Recorrer el sistema e identificar mantenimiento pendiente | Falta | No hay lista de comprobación de recorrido. |
| 3 | Mostrar gestión de datos, seguridad y mejoras aplicadas | Parcial | `SEGURIDAD_PROMPT.md` y `EGM.md`; falta guion de demostración. |
| 4 | Ejecutar el componente en vivo con casos reales | Parcial | `tests/` y 256 pruebas reportadas; no hay casos de demostración preparados. |
| 5 | Mostrar entradas, inferencias y razonamiento | Parcial | `docs/02` y `ai/EGM.md`; no hay vista de traza para la demo. |
| 6 | Presentar evidencias de precisión y tiempo de respuesta | Parcial | `auditoria` guarda latencia; falta informe de precisión y latencia. |
| 7 | Comparar resultados anteriores y actuales | Falta | No hay línea base ni comparación antes/después. |
| 8 | Explicar aprendizaje y actualización | Parcial | `REPASO.md`, `design_draft.md` y código nuevo; falta explicación final consolidada. |
| 9 | Probar operatividad y resolver fallos críticos | Parcial | 256 pruebas reportadas; falta prueba de humo contra el servicio real y PHP. |
| 10 | Testear el componente inteligente | Cubierto | `pytest -q`: 256 passed, 1 warning reportados; reejecutar antes de la defensa. No cubre proveedores reales ni PHP en producción. |
| 11 | Estudiar el sistema a fondo | Externo | Depende del equipo; no se verifica en el repositorio. |
| 12 | Comprobar que la demo coincida con las diapositivas | Falta | No hay diapositivas ni guion en el repositorio. |

## 5. Backups y usuario no root

### 5.1 aaPanel

aaPanel sirve para programar backups de sitios y bases MariaDB desde sus tareas cron. No reconoce SQLite como base de datos, así que el respaldo de `storage/midi.db` debe ser un script propio.

Secuencia recomendada:

1. **MariaDB:** tarea de backup de base de datos en aaPanel, con retención y copia remota si el plan lo permite.
2. **Sitio PHP:** backup del directorio del sitio, excluyendo logs y caché.
3. **SQLite:** script programado con `sqlite3 storage/midi.db ".backup '/ruta/backups/midi-$(date +%F-%H%M).db'"`, o copia del archivo con el servicio detenido.
4. **FastAPI:** archivo `tar.gz` del proyecto sin `.venv`, `__pycache__`, `storage/*.db` (se respalda aparte) y con `.env` cifrado.
5. **Sistema:** configuración del gestor (`Supervisor` o unidad `midi.service`), configuración de Apache/Nginx, `.env` de PHP y claves.
6. **Fuera del VPS:** copia a otro destino (rclone, rsync, S3 o snapshot del proveedor). Una copia en el mismo disco no cuenta.
7. **Restauración:** probar en un entorno de staging. Verificar `PRAGMA integrity_check`, `PRAGMA foreign_key_check`, arranque del servicio y una consulta de humo.
8. **Retención:** definir cuántos diarios, semanales y mensuales se conservan.

### 5.2 Usuario no root

El instalador `deploy/install-midi-service.sh` define `User=www` para systemd, pero en este VPS el componente corre bajo Supervisor (`chatbotfastapi`) con `user=root`; la configuración objetivo es `www`. La tarea pendiente es:

- crear un usuario administrador con `sudo` y desactivar el login directo de `root` por SSH;
- usar ese usuario para el despliegue y las tareas de aaPanel;
- mantener `midi.service` (o el programa de Supervisor) con `User=www`;
- revisar permisos de `storage/`, `knowledge/`, `.env` y backups;
- documentar cómo recuperar el acceso si se bloquea `root`.

## 6. Prioridad inmediata

1. Contratos `EGM.md` de `context/php`, `scripts/` y `storage/migrations/` ya creados y enlazados; mantenerlos sincronizados con el código.
2. `REPASO.md` ya quedó marcado como histórico; `SEGURIDAD_PROMPT.md` ya está enlazado desde el README y desde el índice de documentación.
3. Escribir el informe de auditoría con hallazgos, soluciones y evidencias; enlazarlo con el plan de mantenimiento y la capacitación.
4. Escribir el runbook de backups/restauración y el de usuario no root.
5. Preparar el guion de demo, los casos reales, la línea base de precisión/latencia y la comparación antes/después.

## 7. Evidencia de pruebas

```text
256 passed, 1 warning in 12.37s   # conteo reportado; reejecutar en el VPS
```

La advertencia es de `google.genai.types` por una API deprecada de Python; no es un fallo de las pruebas. En esta copia no hay Python instalado, así que el resultado debe reconfirmarse con `python -m pytest -q` antes de la defensa.
