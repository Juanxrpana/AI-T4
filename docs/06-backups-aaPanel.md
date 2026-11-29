# Backups automáticos de MIDI con aaPanel

* **Autor:** Juanxrpana
* **Fecha:** 2026-11-29
* **Alcance:** respaldo y restauración de SQLite, archivos del componente, `.env`, unidad `systemd`, MaríaDB y sitio PHP en un VPS con aaPanel.
* **Supuestos:** proyecto en `/www/wwwroot/AI-T4`, servicio `midi`, usuario del servicio `www`, base SQLite en `/www/wwwroot/AI-T4/storage/midi.db`.

## 1. Qué respalda aaPanel solo y qué necesita script

| Elemento | Herramienta | Nota |
|---|---|---|
| Base MariaDB del sistema PHP | aaPanel → Cron → Backup Database | Backup nativo; configurar retención y copia remota. |
| Archivos del sitio PHP | aaPanel → Cron → Backup Website | Incluye el código y, si está dentro del sitio, el `.env`. Verificar que no excluya archivos ocultos. |
| SQLite `storage/midi.db` | Script propio | aaPanel no lo reconoce como base de datos. Usar `sqlite3 .backup`, no `cp` con el servicio encendido. |
| Código FastAPI, `knowledge/`, migraciones | Script propio | `tar.gz` excluyendo `.venv`, caché, bases y debug. |
| `.env` y unidad `midi.service` | Script propio | Cifrar el `.env` antes de sacarlo del VPS. |
| VPS completo | Snapshot del proveedor o `restic`/`borg` | aaPanel no reemplaza una imagen completa del servidor. |

## 2. Preparación en el VPS

```bash
sudo apt update
sudo apt install -y sqlite3 util-linux gzip tar
# Opcional para copia fuera del VPS:
# sudo apt install -y rclone
```

Comprobar rutas:

```bash
ls -l /www/wwwroot/AI-T4/storage/midi.db
systemctl status midi --no-pager
```

Crear el directorio de backups con permisos restringidos:

```bash
sudo install -d -m 700 -o root -g root /www/backup/midi
sudo install -d -m 700 -o root -g root /www/backup/midi/db
sudo install -d -m 700 -o root -g root /www/backup/midi/files
sudo install -d -m 700 -o root -g root /www/backup/midi/config
sudo install -d -m 700 -o root -g root /www/backup/midi/git
```

## 3. Script de backup

El script vive en el repositorio como `scripts/backup_midi.sh`. No se copia aquí para que el documento y el código no se desincronicen: si cambia el script, cambia una sola fuente.

Qué hace, en orden:

| Paso | Resultado |
|---|---|
| 1. SQLite | `sqlite3 .backup` en caliente, `PRAGMA integrity_check`, `PRAGMA foreign_key_check` y `gzip -9` |
| 2. Código | `tar.gz` sin `.venv`, cachés, `storage/*.db`, `storage/debug_ia`, `.env` ni `.git` |
| 3. Git | `bundle --all` (incluye `refs/stash`), `stash list`, `status` y parches sin commit |
| 4. Configuración | `.env` y unidad `midi.service`, cifrados con GPG si `BACKUP_GPG_RECIPIENT` está definido |
| 5. Huellas | `checksums-<fecha>.sha256` de cada artefacto, para verificar copia y restauración |
| 6. Copia remota | `rclone` si `RCLONE_REMOTE` está definido |
| 7. Rotación GFS | domingo a `weekly/`, día 1 a `monthly/`, con enlaces duros (no duplican espacio) |
| 8. Retención | 14 diarios, 8 semanales, 6 mensuales |
| 9. Concurrencia | `flock`: si ya hay una ejecución en curso, sale sin solapar |

`APP_DIR` se detecta como la carpeta padre del propio script, así que funciona igual en `/www/wwwroot/AI-T4` que en cualquier otra ruta; se puede forzar con `APP_DIR=/ruta`.

Instalación y prueba manual antes de programarlo:

```bash
# En el VPS, con el script ya subido (scp o Files de aaPanel)
sudo chmod 700 /www/wwwroot/AI-T4/scripts/backup_midi.sh
sudo /www/wwwroot/AI-T4/scripts/backup_midi.sh
sudo tail -n 30 /www/backup/midi/backup.log
sudo ls -lh /www/backup/midi/db /www/backup/midi/files /www/backup/midi/config /www/backup/midi/git
```

El resultado correcto termina en `Backup terminado` y deja un `midi-*.db.gz`, un `project-*.tar.gz`, un `repo-*.bundle`, un `checksums-*.sha256` y, si hay clave pública, un `config-*.tar.gz.gpg`.

> La justificación de por qué cron, por qué copias totales o parciales y de dónde sale la frecuencia está en [`07-justificacion-backups.md`](./07-justificacion-backups.md). Este documento solo explica el cómo.

### 3.1 Git, stash y cambios sin commit

El `tar` del proyecto excluye `.git`; por eso el stash no se guarda ahí. El script lo respalda aparte:

- `git bundle create repo-<fecha>.bundle --all` incluye ramas, remotos y `refs/stash`. Se verificó con `git bundle list-heads`: el bundle contiene `refs/stash`.
- `stash-<fecha>.txt` guarda la salida de `git stash list`.
- `status-<fecha>.txt`, `unstaged-<fecha>.patch` y `staged-<fecha>.patch` guardan el estado y los cambios sin commit.
- Si `BACKUP_DOTGIT=1`, se guarda también `.git` completo en `dotgit-<fecha>.tar.gz`; eso conserva el reflog del stash exactamente, pero ocupa más y puede contener secretos de configuración. Cifrarlo si sale del VPS.

Verificar que el stash esté en el bundle:

```bash
git -C /www/wwwroot/AI-T4 bundle list-heads /www/backup/midi/git/repo-*.bundle | grep refs/stash
```

Restaurar el bundle y el stash:

```bash
git clone /www/backup/midi/git/repo-AAAA-MM-DD-HHMMSS.bundle /tmp/midi-restore
cd /tmp/midi-restore
git stash list
git stash apply <sha-de-refs-stash>   # o git checkout -b rescue <sha>
```

Si el bundle no muestra `refs/stash`, restaurar `dotgit-<fecha>.tar.gz` sobre un clon y ejecutar `git stash list`.

**Estado del repositorio:** el script revisa `git status --porcelain` y, si encuentra conflictos sin resolver (`UU`, `AA`, `DD`…), escribe una advertencia en el log. Un backup con conflictos no es un release limpio, así que conviene resolver el merge antes de desplegar o de presentar la demo.

## 4. Tareas en aaPanel

En aaPanel, abrir **Cron** o **Tareas programadas** y crear:

| Tarea | Tipo | Horario | Contenido |
|---|---|---|---|
| Backup MIDI | Shell Script | Diario 02:00 | `/bin/bash /www/wwwroot/AI-T4/scripts/backup_midi.sh >> /www/backup/midi/cron.log 2>&1` |
| Backup MariaDB | Backup Database | Diario 02:30 | Base del sistema PHP; retención y copia remota si el plan lo permite. |
| Backup sitio PHP | Backup Website | Diario 03:00 | Sitio del CEM; verificar que incluya `.env` y archivos ocultos. |
| Limpieza o verificación | Shell Script | Diario 07:00 | Comprobar que el backup más reciente tenga menos de 26 horas. |

Para la verificación diaria:

```bash
find /www/backup/midi/db -name 'midi-*.db.gz' -mmin -1560 | grep -q . \
  || echo "ALERTA: no hay backup SQLite reciente" | mail -s "Backup MIDI" admin@ejemplo.com
```

Si no hay correo configurado, revisar `cron.log` y el estado de la tarea en aaPanel. La copia remota se configura con `RCLONE_REMOTE` en el entorno de la tarea o dentro del script.

## 5. Restauración

No restaurar directamente sobre producción sin probar antes en staging.

```bash
# 1. Detener el servicio
sudo systemctl stop midi

# 2. Guardar la base actual y limpiar WAL/SHM
sudo cp /www/wwwroot/AI-T4/storage/midi.db /www/wwwroot/AI-T4/storage/midi.db.pre-restore-$(date +%Y%m%d-%H%M%S) 2>/dev/null || true
sudo rm -f /www/wwwroot/AI-T4/storage/midi.db-wal /www/wwwroot/AI-T4/storage/midi.db-shm

# 3. Descomprimir y verificar
gunzip -c /www/backup/midi/db/midi-AAAA-MM-DD-HHMMSS.db.gz > /tmp/midi-restore.db
sqlite3 /tmp/midi-restore.db 'PRAGMA integrity_check;'
sqlite3 /tmp/midi-restore.db 'PRAGMA foreign_key_check;'

# 4. Instalar con el dueño correcto
sudo install -o www -g www -m 640 /tmp/midi-restore.db /www/wwwroot/AI-T4/storage/midi.db

# 5. Restaurar configuración si hace falta
# sudo tar -xzf /www/backup/midi/config/config-....tar.gz -C /
# Revisar /www/wwwroot/AI-T4/.env y /etc/systemd/system/midi.service

# 6. Arrancar y comprobar
sudo systemctl daemon-reload
sudo systemctl start midi
curl -fsS http://127.0.0.1:8000/ && echo
sudo systemctl status midi --no-pager
```

Después de restaurar, ejecutar una consulta de humo contra `/orientar` o abrir el chat y verificar que el catálogo, la sesión y la auditoría respondan.

## 6. Retención y copia fuera del VPS

- Diarios: 14 días.
- Semanales: 8 semanas.
- Mensuales: 6 meses.

El script aplica las tres capas con rotación GFS: el domingo enlaza la copia diaria en `weekly/` y el día 1 en `monthly/` mediante enlaces duros, así que se puede purgar la diaria sin perder la semanal ni la mensual. Antes de restaurar, verificar las huellas:

```bash
cd /www/backup/midi && sha256sum -c checksums-AAAA-MM-DD-HHMMSS.sha256
```

- Una copia fuera del VPS. Si no hay rclone, usar snapshot del proveedor o descarga manual periódica.
- El `.env` y la base contienen datos sensibles. Cifrar la copia remota y restringir el acceso al directorio `/www/backup/midi` a `root:root` con modo `700`.
- El backup de SQLite contiene datos clínicos; aplicar la misma política de retención que la base.

## 7. Verificación mensual

1. Restaurar el backup más reciente en staging.
2. Ejecutar `PRAGMA integrity_check` y `PRAGMA foreign_key_check`.
3. Arrancar el servicio y probar `/`, `/orientar` y `GET /auditoria`.
4. Medir el tiempo de restauración.
5. Registrar el resultado y corregir el script si falla.

## 8. Usuario no root

El servicio ya corre como `www`, pero el instalador y aaPanel usan root. Para reducir privilegios:

- crear un usuario administrador con `sudo` y desactivar el acceso SSH directo de `root`;
- usar ese usuario para desplegar y para las tareas de aaPanel;
- mantener `midi.service` con `User=www`;
- restringir `/www/wwwroot/AI-T4/.env` a `600` y el directorio de backups a `700`;
- documentar cómo recuperar el acceso si se bloquea el usuario.
