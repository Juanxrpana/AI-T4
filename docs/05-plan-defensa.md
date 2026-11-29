# Plan de defensa — chequeo con EGM Bootstrap

* **Autor:** Juanxrpana
* **Fecha:** 2026-11-28
* **Alcance:** inventario del repositorio, contratos `EGM.md` existentes, documentación de diseño y checklist de defensa de los bloques 2 y 3.
* **Método:** BFS de directorios, lectura de contratos y documentos, ejecución de pruebas. No se modificó código.

## 1. Estado del repositorio

| Elemento | Resultado |
|---|---|
| Directorios inventariados | 14 |
| Directorios con código | `ai`, `config`, `context/php`, `deploy`, `scripts`, `storage`, `tools` y la raíz |
| Pruebas ejecutadas | `182 passed, 1 warning` con `pytest -q` |
| Contratos `EGM.md` | Existen en raíz, `ai`, `config`, `storage`, `tools` y `deploy`; faltan en `context`, `scripts` y `storage/migrations` |
| Estado Git | `stash@{0}` preservado; el árbol quedó resuelto y staged. La rama `backup/guard-stash` apunta al stash. |
| Documentación de diseño | `docs/01` a `docs/04`, `EGM.md`, `metodologia.md`, `REPASO.md`, `SEGURIDAD_PROMPT.md` |

## 2. Contradicciones que hay que resolver antes de la defensa

### 2.1 Una tabla `dominio_elemento` contra ocho tablas en el código

La decisión del brief y del diseño es una sola tabla `dominio_elemento` con FK a `dominio`. El código actual no hace eso: `storage/schema.sql` crea tablas separadas:

- `dominio_palabra_clave`
- `dominio_senal_alarma`
- `dominio_pregunta`
- `dominio_especialidad`
- `dominio_prueba`
- `dominio_asociacion`
- `dominio_descartar`
- `dominio_ejemplo`

`scripts/seed_kb.py` consulta `dominio_pregunta`. Por tanto, si el profesor pregunta por el modelo relacional, el código y la decisión no coinciden. Hay que elegir una de dos rutas y ejecutarla:

1. Cambiar el esquema y el código a `dominio_elemento` con `tipo`, como se decidió.
2. Aceptar las tablas separadas y actualizar el diseño y la decisión, explicando que cada tipo tiene su FK a `dominio`.

No se puede presentar la decisión de una tabla y el esquema de ocho tablas al mismo tiempo.

### 2.2 Los contratos `EGM.md` están desactualizados

El código nuevo no está reflejado en los contratos:

- `EGM.md` raíz no menciona `context/`, `scripts/` ni `storage/migrations/`; sigue diciendo que `storage` no tiene FK y que `deploy` no tiene contrato, cuando `storage/db.py` ya tiene `conectar()` con `foreign_keys=ON`, WAL y `busy_timeout`.
- `ai/EGM.md` no documenta `ai/confianza.py`, `ai/evidencia.py` ni `ai/guard.py`.
- `storage/EGM.md` no documenta `storage/schema.sql`, `storage/migrations/` ni `storage/db.py:unidad_de_trabajo`.
- `scripts/seed_kb.py` y `context/php` no tienen contrato.
- `storage/migrations` tiene `README.md`, pero no `EGM.md`.

### 2.3 La documentación de presentación quedó atrás del código

- `docs/03-base-de-conocimiento-relacional.md` dice que el modelo relacional es una propuesta no desplegada. `storage/schema.sql` y las migraciones ya existen.
- `docs/02-arquitectura-componente-inteligente.md` no menciona `ai/guard.py` ni el flujo de `confianza`/`evidencia`.
- `REPASO.md` habla de 32 pruebas; hoy hay 182.
- `SEGURIDAD_PROMPT.md` existe y es relevante para la defensa, pero no está enlazado desde el índice de `docs/`.

## 3. Checklist Bloque 2 — Desarrollo técnico

| # | Tarea | Estado | Evidencia o falta |
|---:|---|---|---|
| 1 | Resumen ejecutivo de logros técnicos del Trayecto 4 | Parcial | `REPASO.md` y `EGM.md` tienen estado y cambios; falta un resumen ejecutivo único. |
| 2 | Estudiar capítulos IV, V, VI y VII | Externo | No es un artefacto del repositorio; no se puede verificar aquí. |
| 3 | Dominar técnica, algoritmo, métricas y estrategias | Parcial | `docs/02`, `docs/03`, `ai/EGM.md` y pruebas; falta una guía consolidada. |
| 4 | Explicar la guía algorítmica: problema, estrategia, datos, métricas, respuesta, razonamiento y aprendizaje | Parcial | Hay piezas en `docs/02`, `docs/03`, `design_draft.md` y `ai/EGM.md`; falta un documento único de guía algorítmica. |
| 5 | Describir metodología, pruebas ejecutadas y hallazgos | Parcial | `metodologia.md` describe el plan; `pytest` da 182 pruebas en verde; falta el informe de hallazgos. |
| 6 | Hallazgos de auditoría y cómo se solventó cada uno | Parcial | `cambios-metodologia.md` y `REPASO.md` tienen cambios y problemas conocidos; falta la matriz hallazgo → solución → evidencia. |
| 7 | Completar auditoría general del sistema y del componente | Falta | Existe el plan en `metodologia.md`, no el informe final de ejecución. |
| 8 | Plan de mantenimiento vinculado a hallazgos | Falta | No hay documento de mantenimiento. |
| 9 | Acciones preventivas, correctivas, evaluativas y adaptativas con evidencias | Falta | No hay plan de acciones ni evidencias asociadas. |
| 10 | Cronograma de capacitación para usuarios y administradores | Falta | No hay cronograma ni material de capacitación. |
| 11 | Trazabilidad hallazgos → mantenimiento → capacitación | Falta | No hay matriz de trazabilidad. |
| 12 | Arquitectura final e integración de módulos, BD, seguridad y componente | Parcial | `docs/01` a `docs/04` y `EGM.md`, pero desactualizados frente a `guard`, `confianza`, `evidencia` y migraciones. |
| 13 | Backups automáticos y restauración en el VPS | Parcial | Runbook en [`06-backups-aaPanel.md`](./06-backups-aaPanel.md) y justificación en [`07-justificacion-backups.md`](./07-justificacion-backups.md); `scripts/backup_midi.sh` listo, falta subirlo al VPS, programar la tarea y probar la restauración. |
| 14 | Cambiar root por un usuario con menos privilegios | Parcial | `deploy/README.md` usa `RUN_USER=www` para el servicio, pero el instalador exige root y no hay runbook de SSH, sudo ni hardening; ver [`06-backups-aaPanel.md`](./06-backups-aaPanel.md), sección 8. |

## 4. Checklist Bloque 3 — Demostración práctica

| # | Tarea | Estado | Evidencia o falta |
|---:|---|---|---|
| 1 | Recorrido en tiempo real por los módulos principales | Falta | No hay guion de recorrido ni orden de módulos. |
| 2 | Recorrer el sistema e identificar mantenimiento pendiente | Falta | No hay lista de comprobación de recorrido. |
| 3 | Mostrar gestión de datos, seguridad y mejoras aplicadas | Parcial | `SEGURIDAD_PROMPT.md` y `EGM.md`; falta guion de demostración. |
| 4 | Ejecutar el componente en vivo con casos reales | Parcial | `tests/` y 182 pruebas; no hay casos de demostración preparados. |
| 5 | Mostrar entradas, inferencias y razonamiento | Parcial | `docs/02` y `ai/EGM.md`; no hay vista de traza para la demo. |
| 6 | Presentar evidencias de precisión y tiempo de respuesta | Parcial | `auditoria` guarda latencia; falta informe de precisión y latencia. |
| 7 | Comparar resultados anteriores y actuales | Falta | No hay línea base ni comparación antes/después. |
| 8 | Explicar aprendizaje y actualización | Parcial | `REPASO.md`, `design_draft.md` y código nuevo; falta explicación final consolidada. |
| 9 | Probar operatividad y resolver fallos críticos | Parcial | 182 pruebas en verde; falta prueba de humo contra el servicio real y PHP. |
| 10 | Testear el componente inteligente | Cubierto | `pytest -q`: 182 passed, 1 warning. No cubre proveedores reales ni PHP en producción. |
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
5. **Sistema:** unidad `midi.service`, configuración de Apache/Nginx, `.env` de PHP y claves.
6. **Fuera del VPS:** copia a otro destino (rclone, rsync, S3 o snapshot del proveedor). Una copia en el mismo disco no cuenta.
7. **Restauración:** probar en un entorno de staging. Verificar `PRAGMA integrity_check`, `PRAGMA foreign_key_check`, arranque del servicio y una consulta de humo.
8. **Retención:** definir cuántos diarios, semanales y mensuales se conservan.

### 5.2 Usuario no root

El servicio ya corre como `www` en `deploy/install-midi-service.sh`, pero el instalador se ejecuta con `sudo` y no hay runbook para la cuenta de SSH. La tarea pendiente es:

- crear un usuario administrador con `sudo` y desactivar el login directo de `root` por SSH;
- usar ese usuario para el despliegue y las tareas de aaPanel;
- mantener `midi.service` con `User=www`;
- revisar permisos de `storage/`, `knowledge/`, `.env` y backups;
- documentar cómo recuperar el acceso si se bloquea `root`.

## 6. Prioridad inmediata

1. Resolver la contradicción `dominio_elemento` contra las ocho tablas de `storage/schema.sql`.
2. Actualizar `EGM.md`, `ai/EGM.md`, `storage/EGM.md` y crear contratos para `context/`, `scripts/` y `storage/migrations/`.
3. Actualizar `docs/02` y `docs/03` para que reflejen `guard`, `confianza`, `evidencia`, `schema.sql` y las migraciones.
4. Escribir el informe de auditoría con hallazgos, soluciones y evidencias; enlazarlo con el plan de mantenimiento y la capacitación.
5. Escribir el runbook de backups/restauración y el de usuario no root.
6. Preparar el guion de demo, los casos reales, la línea base de precisión/latencia y la comparación antes/después.

## 7. Evidencia de pruebas

```text
182 passed, 1 warning in 12.37s
```

La advertencia es de `google.genai.types` por una API deprecada de Python; no es un fallo de las pruebas.
