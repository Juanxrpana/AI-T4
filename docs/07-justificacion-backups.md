# Justificación de la estrategia de respaldo

* **Autor:** Juanxrpana
* **Fecha:** 2026-11-29 · **Actualizado:** 2026-12-03
* **Alcance:** por qué se respalda con `cron`, por qué se eligen copias totales, parciales o incrementales y de dónde sale la frecuencia y la retención.
* **Implementación:** `scripts/backup_midi.sh` (MIDI), tareas nativas de aaPanel (MariaDB y sitio PHP).
* **Runbook operativo:** [`06-backups-aaPanel.md`](./06-backups-aaPanel.md).

> Este documento responde tres preguntas de defensa: **por qué cron**, **por qué ese tipo de backup** y **por qué esa frecuencia**. No describe los comandos paso a paso; para eso está el runbook 06.

## 0. Resumen de decisiones

| Decisión | Elección | Motivo en una línea | Referencia |
|---|---|---|---|
| Programador | `cron` del sistema operativo, gestionado desde aaPanel | No depende de que la aplicación esté sana y sobrevive a sus reinicios | POSIX.1-2017 (crontab); ISO/IEC 27001:2022 A.8.13 |
| SQLite `midi.db` | Total, diario, en caliente con `sqlite3 .backup` | Base pequeña (referencia histórica: 176 KB), restauración en segundos, no existe incremental nativo | NIST SP 800-34 Rev.1 |
| Código MIDI + `knowledge/` | Total diario con exclusiones (parcial selectivo) | Se reconstruye de Git, pero se respalda lo no versionado | A.8.13; minimización de datos |
| `.env` y conf. del gestor del servicio | Total diario y **opcional** (`BACKUP_ENV`), cifrado si se incluye | Sin claves el servicio no arranca; se gestionan como secreto aparte | A.8.24 (criptografía) |
| MariaDB del PHP | Total diario + `binlog` para punto en el tiempo | Es la fuente de verdad clínica | NIST SP 800-34 §3.2 |
| Sitio PHP | Total diario | Tamaño pequeño y restauración simple | A.8.13 |
| Frecuencia | Diaria, 02:00 / 02:30 / 03:00 | RPO exigido de 24 h y ventana de bajo tráfico | BIA (ISO 22301) |
| Retención | 14 diarios / 8 semanales / 6 mensuales (GFS) | Cubre error operativo, corrupción latente y auditoría académica | ISO 15489-1; A.8.13 |
| Copia externa | rclone cifrado a Cloudflare R2 | Un backup en el mismo disco no es un backup | CISA/US-CERT |
| Verificación | `integrity_check`, `foreign_key_check`, SHA-256 y restauración mensual | A.8.13 exige **probar** el respaldo, no solo generarlo | A.8.13; NIST CP-9(1) |

## 1. Activos, criticidad y RPO/RTO

Método: análisis de impacto al negocio (BIA) según ISO/IEC 22301:2019 y NIST SP 800-34 Rev.1. Para cada activo se fija primero **cuánto dato se puede perder** (RPO) y **cuánto tiempo se puede estar caído** (RTO), y de ahí se derivan el tipo de copia y la frecuencia.

| Activo | Contenido | Criticidad | RPO | RTO | Por qué |
|---|---|---|---|---|---|
| MariaDB del sistema PHP | Pacientes, citas, historia clínica | **Crítico** | 24 h (15 min con `binlog`) | 4 h | Es la única fuente de verdad clínica. Su pérdida no se reconstruye desde MIDI. |
| Sitio PHP | Código, módulos, vistas | Alto | 24 h | 2 h | Reproducible desde Git, pero producción puede tener cambios sin commit. |
| SQLite `storage/midi.db` | `sesiones`, `mensajes`, `memoria`, `auditoria`, KB aprendida | **Medio-alto** | 24 h | 1 h | **No** contiene la historia clínica: MIDI lee por HTTP y no escribe en la base del CEM. |
| Código MIDI + `knowledge/` | FastAPI, reglas, conocimiento curado | Alto | 24 h | 2 h | Versionado en Git; el bundle cubre ramas, `stash` y cambios sin commit. |
| `.env` + conf. del gestor (`supervisor` o `midi.service`) | Claves de IA, URL del PHP, arranque del servicio | **Crítico** | 24 h | 30 min | No están en Git; si no se incluyen en el respaldo, la copia vive en el gestor de contraseñas |

> **Consecuencia de diseño:** el RPO de 24 h es defendible porque el activo clínico no vive en MIDI. Lo único irreemplazable de `midi.db` son los ejemplos aprendidos (`dominio_ejemplo`), los dominios aprendidos (`dominio_aprendido`) y la auditoría append-only. Perder 24 h implica reenseñar ejemplos acotados y abrir un hueco de trazabilidad, no perder historia clínica. Si la auditoría se vuelve requisito formal, la misma tarea pasa a horaria sin tocar el script.

Cifras de referencia de una base anterior: 176 KB, 65 filas de auditoría, 131 mensajes, 17 sesiones. Esta copia no incluye `storage/midi.db`, así que hay que recalcularlas en el VPS antes de la defensa:

```bash
du -h /www/wwwroot/AI-T4/storage/midi.db
sqlite3 /www/wwwroot/AI-T4/storage/midi.db \
  "SELECT (SELECT COUNT(*) FROM auditoria) AS auditoria,
          (SELECT COUNT(*) FROM sesiones)  AS sesiones,
          (SELECT COUNT(*) FROM mensajes)  AS mensajes;"
```

## 2. Cómo se decidió (método en siete pasos)

1. **Inventario de activos y flujo de datos.** Se separó lo que produce MIDI (auditoría, memoria, conocimiento) de lo que solo consume (catálogo, pacientes, historia clínica del PHP). Ese corte define qué es irrecuperable.
2. **Clasificación e impacto por hora de pérdida.** Se preguntó qué se rompe si el dato desaparece y por cuánto tiempo: atención al paciente (no se rompe), trazabilidad de la orientación (se rompe), operación del chat (se degrada).
3. **Fijación de RPO/RTO** con la tabla de la sección 1. El RPO se fijó por impacto, no por capacidad técnica.
4. **Elección del tipo de copia** por activo, según tamaño, tasa de cambio y costo de restauración (sección 4).
5. **Elección de la ventana horaria** con datos reales de uso, no por intuición (sección 5).
6. **Elección de la retención** combinando requisito de trazabilidad, costo de almacenamiento y esquema GFS (sección 6).
7. **Verificación y ajuste.** Cada mes se restaura en staging y se mide el RTO real. Si el RTO medido supera el objetivo, se cambia el tipo de copia o se automatiza la restauración.

La regla que conecta todo: **intervalo entre copias ≤ RPO**. Con RPO de 24 h, la copia diaria es suficiente; con RPO de 15 min, haría falta `binlog` o copia horaria.

## 3. Por qué `cron` y bajo qué estándar

### 3.1 Qué es y qué estándar lo define

`cron` es el planificador de tareas del sistema operativo. Su formato de tabla (`minuto hora día-mes mes día-semana`) está definido en **POSIX.1-2017 / IEEE Std 1003.1-2017**, y las implementaciones habituales son `cronie` (RHEL/AlmaLinux, base de aaPanel) y `Vixie cron` (Debian/Ubuntu). aaPanel no inventa un planificador: escribe la tarea en el `crontab` de `root` (`/var/spool/cron/root` en RHEL, `/var/spool/cron/crontabs/root` en Debian).

Normas que exigen respaldo **programado, probado y documentado**:

| Norma | Requisito | Cómo se cumple |
|---|---|---|
| ISO/IEC 27001:2022, A.8.13 | Copias conforme a una política acordada y **probadas periódicamente** | Política en este documento; prueba de restauración mensual (06 §7) |
| ISO/IEC 27002:2022, 8.13 | La política define frecuencia, retención, ubicación, cifrado y responsables | Secciones 4, 5, 6 y 7 |
| NIST SP 800-53 Rev.5, CP-9 | Respaldar información de usuario y de sistema y **documentar** el proceso | `backup_midi.sh` + este documento |
| NIST SP 800-53 Rev.5, CP-9(1) | Probar confiabilidad e integridad de las copias | `integrity_check`, `foreign_key_check`, SHA-256, restauración mensual |
| NIST SP 800-53 Rev.5, CP-9(8) | Protección criptográfica del respaldo | GPG para `.env` y unidad; cifrado del destino remoto |
| NIST SP 800-34 Rev.1 | Plan de contingencia con RTO/RPO y tipos de copia | Secciones 1 y 4 |
| ISO/IEC 22301:2019 | Continuidad basada en BIA | Sección 2, pasos 1–3 |
| ISO 15489-1:2016 | Integridad, autenticidad y retención de registros | Auditoría append-only + retención GFS |
| CISA/US-CERT (regla 3-2-1) | Tres copias, dos medios, una fuera del sitio | Sección 7 |
| LOPDP (Ecuador, 2019) y su Reglamento General | Seguridad, confidencialidad y minimización de datos personales | Cifrado, exclusión de `debug_ia`, acceso `700` |

> Las referencias legales ecuatorianas se citan por principio. Antes de la defensa conviene confirmar con la norma vigente el plazo de conservación de la historia clínica y el artículo exacto de la LOPDP; no se afirma un número de años que no esté verificado en el texto oficial.

### 3.2 Por qué cron y no otra cosa

| Alternativa | Ventaja | Problema para este caso |
|---|---|---|
| **`cron` (elegido)** | Nativo, sobrevive reinicios, corre como `root`, auditable en `/var/log/cron`, aaPanel lo administra | Si el VPS está apagado a las 02:00, esa ejecución se pierde |
| `systemd` timer | `Persistent=true` recupera ejecuciones perdidas; journal integrado | Otra unidad que mantener y aaPanel no lo muestra en su panel de tareas |
| Planificador dentro de FastAPI (`APScheduler`) | Ve el estado de la app | Muere con la app y comparte sus fallos: si un request deja la base bloqueada o el proceso queda sin memoria, el respaldo falla justo cuando más se necesita |
| Manual / a demanda | Cero configuración | No es periódico ni auditable; depende de que alguien se acuerde |

La decisión es **cron a nivel de sistema operativo** porque el respaldo no debe depender de la salud del proceso respaldado (principio de independencia del mecanismo de recuperación). La debilidad conocida —una ejecución perdida si el VPS está apagado— se compensa con la tarea de verificación de las 07:00, que alerta si la copia más reciente tiene más de 26 horas, y con `flock` para que dos ejecuciones nunca se solapen.

## 4. Totales, parciales e incrementales

Definiciones según NIST SP 800-34 Rev.1:

- **Total (full):** copia completa del activo. Restaurar = un solo archivo.
- **Incremental:** solo lo cambiado desde la última copia de cualquier tipo. Restaurar exige la total + toda la cadena.
- **Diferencial:** solo lo cambiado desde la última total. Restaurar exige la total + el último diferencial.
- **Parcial selectivo:** copia total de un subconjunto deliberado (se excluyen cachés, entornos virtuales, secretos o datos personales innecesarios).

| Activo | Tipo elegido | Por qué |
|---|---|---|
| SQLite `midi.db` | **Total diario** | Base pequeña (medir en el VPS). `sqlite3 .backup` es atómico y en caliente; SQLite no tiene incremental nativo. Una total restaura en un comando y no arrastra cadenas. |
| Código MIDI | **Parcial selectivo, total diario** | Se excluyen `.venv`, `__pycache__`, `*.pyc`, `storage/*.db` (van aparte), `storage/debug_ia` (payloads con datos clínicos) y `.env` (va cifrado aparte). Se reconstruye con `requirements.txt`, así que respaldarlo sería ruido. |
| Git | **Total (bundle `--all`)** | El bundle incluye ramas, remotos y `refs/stash`. Git comprime con deltas internamente, así que el historial ya es incremental sin que el script lo gestione. Además se guardan `stash list`, `status` y parches de lo no commiteado. |
| `.env` + unidad systemd | **Total diario, cifrado** | Unos pocos KB y crítico. No están en Git, así que no hay otra fuente. |
| MariaDB del PHP | **Total diario + `binlog`** | La total diaria cubre el RPO de 24 h. Con `binlog` habilitado se puede recuperar a un punto en el tiempo (RPO ~15 min) sin copias incrementales propias: el `binlog` **es** el incremental lógico. |
| Sitio PHP | **Total diario** | Código y assets pequeños; la restauración es copiar el directorio. |

### 4.1 Por qué no incrementales por defecto

- **Costo de restauración (RTO):** una incremental obliga a reproducir la total más N incrementales en orden. Con una base pequeña el ahorro de espacio es irrelevante frente al riesgo de que un eslabón esté corrupto.
- **Propagación de errores:** una corrupción lógica se propaga a todos los incrementales siguientes; la total diaria acota la ventana a 24 h.
- **Soporte de herramienta:** `sqlite3 .backup` genera una base completa; no existe un incremental estándar de SQLite que sea seguro en caliente.
- **Costo real:** medir en el VPS. Esta copia no incluye `.git`; los archivos respaldables y la base deben pesarse con `du -sh` antes de fijar el tamaño. Las 28 copias retenidas (14 diarias + 8 semanales + 6 mensuales) son pequeñas para este proyecto y las semanales/mensuales son enlaces duros, así que no duplican espacio.

**Umbral para cambiar de estrategia:** si `midi.db` supera ~2 GB, o si el RPO exigido baja de 1 hora, se reevalúa con copias horarias de SQLite (siguen siendo totales) o con `restic`/`borg` para deduplicación incremental en el destino remoto.

### 4.2 Por qué el backup de archivos es parcial

Excluir no es ahorrar espacio, es **reducir superficie**:

- `.venv` y `__pycache__` son artefactos regenerables; incluirlos hace la copia más grande y más difícil de revisar.
- `storage/debug_ia` guarda payloads crudos que pueden contener datos clínicos. Respaldarlo contradice la minimización de datos de la LOPDP y multiplica el riesgo si la copia sale del VPS.
- `.env` se separa para cifrarlo y para poder rotar claves sin rehacer la copia del código.

## 5. Frecuencia: de dónde sale el 02:00

### 5.1 La regla

La frecuencia no se eligió por costumbre: se deriva del RPO. Si el RPO es 24 h, la copia debe ejecutarse al menos cada 24 h. La ventana se eligió con evidencia de uso y se escalonó para no competir por I/O con los otros respaldos.

### 5.2 Pérdida máxima esperada

| Activo | Frecuencia | Pérdida máxima | Comentario |
|---|---|---|---|
| `midi.db` | Diaria 02:00 | Hasta 24 h de sesiones, mensajes y auditoría | Aceptable: no hay historia clínica; los ejemplos aprendidos son acotados |
| MariaDB | Diaria 02:30 | Hasta 24 h; ~15 min con `binlog` | El `binlog` es la palanca para bajar el RPO sin cambiar el esquema de copias |
| Sitio PHP | Diaria 03:00 | Hasta 24 h | Reproducible desde Git en su mayoría |
| Código y configuración | Diaria 02:00 | Hasta 24 h | Cambian poco; el bundle conserva el historial |

### 5.3 Cómo se valida la ventana con datos

En lugar de asumir que la clínica está vacía de madrugada, se mide la hora de mayor actividad con la propia auditoría. `ts` está en UTC, así que se resta el huso de Ecuador (UTC-5):

```sql
SELECT substr(datetime(ts, '-5 hours'), 12, 2) AS hora_local,
       COUNT(*) AS consultas
FROM auditoria
GROUP BY hora_local
ORDER BY consultas DESC;
```

Criterio: la ventana elegida debe quedar **fuera de las dos horas de mayor volumen** y separada del respaldo de MariaDB para que los `dump` no coincidan. De ahí el escalonamiento 02:00 → 02:30 → 03:00. En Ecuador no hay horario de verano, así que la ventana es estable todo el año; aun así el script no depende de la hora local para calcular fechas, usa la del sistema.

### 5.4 Por qué no cada hora o cada minuto

Se podría: la base es pequeña y el costo de almacenamiento es trivial. No se hace porque (a) el RPO exigido es 24 h, (b) cada ejecución añade rotación, copia remota y ventana de I/O, y (c) más copias no reducen el riesgo si nunca se prueba la restauración. La decisión es proporcional al impacto, no a la capacidad técnica. Queda documentado el cambio: pasar la tarea de aaPanel a cada hora no requiere tocar el script.

### 5.5 Calendario resultante

| Hora | Tarea | Origen |
|---|---|---|
| 02:00 | `backup_midi.sh` (SQLite, código, Git, config, GFS, SHA-256) | cron de aaPanel |
| 02:30 | Backup Database (MariaDB) | cron nativo de aaPanel |
| 03:00 | Backup Website (sitio PHP) | cron nativo de aaPanel |
| 07:00 | Verificación de frescura (< 26 h) y alerta | cron de aaPanel |

## 6. Retención: 14 diarios, 8 semanales, 6 mensuales

Esquema **GFS** (grandfather–father–son), el más usado cuando se combinan requisitos operativos y de auditoría:

| Nivel | Cantidad | Cubre | Por qué ese número |
|---|---|---|---|
| Diario | 14 | Error operativo reciente (borrado accidental, migración fallida) | Dos semanas permiten detectar un problema después de un fin de semana y dos ciclos de trabajo |
| Semanal | 8 | Corrupción lógica latente | Un fallo que se descubre tarde suele tener más de un mes; ocho semanas dan margen |
| Mensual | 6 | Trazabilidad académica y auditoría del proyecto | Cubre el semestre de ejecución y la defensa |
| Externo | Según proveedor | Pérdida total del VPS | Un backup en el mismo disco no protege del fallo del disco ni del borrado del servidor |

La retención no es solo técnica: ISO 15489-1 y A.8.13 piden que la retención responda a requisitos legales y operativos, y la LOPDP pide no conservar datos personales más de lo necesario. Por eso hay un límite superior explícito (6 meses) y no una copia infinita.

## 7. 3-2-1-1-0: dónde está cada copia

| Propiedad | Cómo se cumple | Estado |
|---|---|---|
| **3** copias | Producción + `/www/backup/midi` + Cloudflare R2 | 2 de 3 (falta configurar R2) |
| **2** medios | Disco del VPS + almacenamiento remoto de R2 | Pendiente de configurar |
| **1** fuera del sitio | rclone cifrado a R2 (proveedor distinto del VPS) | Pendiente de configurar |
| **1** inmutable / offline | Object lock o versionado en el destino, o copia desconectada | Pendiente |
| **0** errores | `integrity_check`, `foreign_key_check`, SHA-256 y restauración mensual | Implementado salvo la restauración mensual, que aún no se ejecuta en el VPS |

Cifrado y acceso:

- `.env` y la unidad se cifran con GPG si `BACKUP_GPG_RECIPIENT` está definido; el resto del destino remoto debe cifrarse en el cliente (rclone `crypt`).
- `/www/backup/midi` es `700` de `root`. La base SQLite contiene datos clínicos derivados de las consultas: misma política que la base del PHP.
- La copia se verifica con `sha256sum -c checksums-*.sha256` antes de restaurar; un backup que no se verifica no es un backup, es una esperanza.

## 8. Límites y pendientes (para no sobreprometer en la defensa)

1. **Copia externa sin configurar.** Mientras `RCLONE_REMOTE` esté vacío, la estrategia es 2-1-0, no 3-2-1. Es el hueco más grande.
2. **Sin copia inmutable.** Un `rm -rf` como root o un ransomware también borra `/www/backup/midi`.
3. **Restauración no probada en el VPS.** El runbook existe (06 §5) y el script valida integridad, pero el ensayo mensual está pendiente.
4. **`binlog` de MariaDB no verificado.** Sin él, el RPO de MariaDB es 24 h, no 15 min.
5. **Estado Git cambiante.** El script avisa si encuentra conflictos sin resolver (`UU`) y guarda bundle, estado y parches. Esta copia no incluye `.git`; verifica rama, conflictos y cambios sin commitear en el repositorio de trabajo antes de la demo.
6. **Los archivos de entorno pueden contener claves reales.** En esta copia existe `gemini.env`; en el VPS está el `.env` con `OPENCODE_API_KEY`, `GEMINI_API_KEY` y la API key compartida. Si alguna copia salió sin cifrar, hay que rotarlas, no solo borrarlas.
7. **Procesos con demasiados privilegios.** El backup corre como root, y el programa `chatbotfastapi` de Supervisor tiene `user=root` pese a que los documentos piden `www`. Migrar a un usuario con `sudo` y cambiar `user=root` por `user=www` (06 §8).

## 9. Anexo: equivalencia entre aaPanel y cron

aaPanel solo es la interfaz; la tarea termina en el `crontab` de `root`. Equivalentes manuales:

```cron
# Respaldo MIDI (lo que crea la tarea "Backup MIDI")
0 2 * * * /bin/bash /www/wwwroot/AI-T4/scripts/backup_midi.sh >> /www/backup/midi/cron.log 2>&1

# Verificación de frescura a las 07:00
0 7 * * * find /www/backup/midi/db -name 'midi-*.db.gz' -mmin -1560 | grep -q . || echo "ALERTA: no hay backup SQLite reciente" | mail -s "Backup MIDI" admin@ejemplo.com
```

Comprobar que la tarea quedó registrada:

```bash
crontab -l | grep backup_midi
tail -n 20 /var/log/cron          # RHEL/AlmaLinux
grep CRON /var/log/syslog         # Debian/Ubuntu
```
