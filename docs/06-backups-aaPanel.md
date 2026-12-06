# Backups automáticos de MIDI con aaPanel

* **Autor:** Juanxrpana
* **Fecha:** 2026-11-29 · **Actualizado:** 2026-12-03
* **Alcance:** respaldo y restauración de SQLite, archivos del componente, `.env`, configuración del gestor del servicio (`Supervisor` o `systemd`), MaríaDB y sitio PHP en un VPS con aaPanel.
* **Supuestos:** proyecto en `/www/wwwroot/AI-T4`, base SQLite en `/www/wwwroot/AI-T4/storage/midi.db`. El componente corre bajo Supervisor de aaPanel (programa `chatbotfastapi`, actualmente `user=root`) o, en la configuración objetivo del instalador, bajo systemd con `User=www`. Ver §8.

## 1. Qué respalda aaPanel solo y qué necesita script

| Elemento | Herramienta | Nota |
|---|---|---|
| Base MariaDB del sistema PHP | aaPanel → Cron → Backup Database | Backup nativo; configurar retención y copia remota. |
| Archivos del sitio PHP | aaPanel → Cron → Backup Website | Incluye el código y, si está dentro del sitio, el `.env`. Verificar que no excluya archivos ocultos. |
| SQLite `storage/midi.db` | Script propio | aaPanel no lo reconoce como base de datos. Usar `sqlite3 .backup`, no `cp` con el servicio encendido. |
| Código FastAPI, `knowledge/`, migraciones | Script propio | `tar.gz` excluyendo `.venv`, caché, bases y debug. |
| `.env` y conf. del gestor (`midi.service` o `supervisor`) | Script propio | Cifrar el `.env` antes de sacarlo del VPS. |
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

# Si el componente corre con systemd (instalador deploy/):
systemctl status midi --no-pager || true

# Si corre con Supervisor de aaPanel (caso documentado en §8):
SUP="$(command -v supervisorctl || echo /www/server/panel/pyenv/bin/supervisorctl)"
"$SUP" status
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
| 4. Configuración | `.env`, unidad `midi.service` si existe y `supervisor.conf` + `supervisorctl status`; cifrados con GPG si `BACKUP_GPG_RECIPIENT` está definido |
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

- `git bundle create repo-<fecha>.bundle --all` incluye ramas, remotos y `refs/stash`. Verifica el resultado en el VPS con `git bundle list-heads` (en esta copia no hay `.git`, así que no se pudo comprobar aquí).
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
# 0. Identificar el gestor real del proceso.
#    En este VPS el programa de Supervisor se llama chatbotfastapi y el
#    binario puede no estar en PATH (aaPanel usa su propio entorno).
SUP="$(command -v supervisorctl || echo /www/server/panel/pyenv/bin/supervisorctl)"
"$SUP" status

# 1. Detener el servicio
sudo "$SUP" stop chatbotfastapi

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
# sudo tar -xzf /www/backup/midi/config/config-....tar.gz -C /tmp/config-restore
# Revisar /www/wwwroot/AI-T4/.env y
# /www/server/panel/plugin/supervisor/profile/chatbotfastapi.ini
# antes de copiarlos a su sitio.

# 6. Arrancar y comprobar
sudo "$SUP" start chatbotfastapi
sleep 3
curl -fsS http://127.0.0.1:8000/ && echo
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

### 6.1 ¿Se respalda el `.env`?

Hay dos políticas válidas y el script soporta ambas con `BACKUP_ENV`.

| Política | Cómo | Ventaja | Coste |
|---|---|---|---|
| **A. Fuera del respaldo** (recomendada aquí) | `BACKUP_ENV=0` y una copia del `.env` en el gestor de contraseñas del equipo | El respaldo automático nunca contiene secretos y se puede copiar a la nube sin cifrar la configuración | Tras un desastre hay que restaurar las claves a mano y regenerar las que falten |
| **B. Dentro, cifrado** | `BACKUP_ENV=1` + `BACKUP_GPG_RECIPIENT`, con la clave privada **fuera** del VPS | Restauración completa en un paso | Hay que custodiar la clave privada; si se pierde, la configuración es irrecuperable |

Lo que no se hace en ningún caso: versionar el `.env` en Git ni dejarlo en claro en un destino remoto. En proyectos profesionales los secretos viven en un gestor de secretos (Vault, AWS Secrets Manager, Doppler) o en el gestor de contraseñas del equipo; el respaldo automático cubre datos y configuración no secreta.

El archivo de rclone (`/root/.config/rclone/rclone.conf`) también contiene credenciales: guárdalo en el gestor de contraseñas y no lo incluyas en la copia remota.

### 6.2 Copia fuera del VPS con rclone

Requisito de la regla 3-2-1: una copia fuera del servidor. Sin esto, un fallo del disco o un `rm -rf` como root se lleva producción y respaldos a la vez.

**Proveedor.** Cualquiera compatible con rclone sirve:

| Proveedor | Coste | Ventaja | Inconveniente |
|---|---|---|---|
| Backblaze B2 | 10 GB gratis | Sencillo, sin navegador, admite Object Lock | Pide tarjeta |
| Cloudflare R2 | 10 GB gratis | Sin coste de salida, S3 compatible | Pide tarjeta y endpoint propio |
| Google Drive | 15 GB gratis | Ya lo tienes | OAuth con navegador, límites de API, no inmutable |
| Otro VPS por SSH/SFTP | Según plan | Control total | Dos servidores que mantener |

**Paso 1. Instalar rclone en el VPS**

```bash
curl https://rclone.org/install.sh | sudo bash
rclone version
```

**Paso 2. Crear el remoto**

```bash
rclone config
# n) New remote
# name> b2
# Storage> Backblaze B2        (elige el número que aparezca en pantalla)
# account> <keyID de la Application Key>
# key> <applicationKey>        (B2 solo la muestra una vez)
# hard_delete> false
# advanced config> n
# y) guardar
```

En Backblaze: *Application Keys → Add a New Application Key*, limitada al bucket `midi-backups`.

Si eliges Google Drive y el VPS no tiene navegador, ejecuta en tu Windows `rclone authorize "drive"`, autoriza, y pega el token JSON cuando el VPS lo pida.

**Paso 3. Probar el acceso**

```bash
rclone lsd b2:
rclone mkdir b2:midi-backups
echo ok > /tmp/rclone-test.txt
rclone copy /tmp/rclone-test.txt b2:midi-backups
rclone ls b2:midi-backups
```

**Paso 4. Cifrar el destino (recomendado)**

Sobre el remoto anterior se crea una capa `crypt`: el proveedor nunca ve nombres ni contenido en claro. Esto protege los datos clínicos de la base.

```bash
rclone config
# n) New remote
# name> midi-crypt
# Storage> crypt
# remote> b2:midi-backups
# password> genera una contraseña larga y guárdala en el gestor de contraseñas
# salt> genera una sal y guárdala también
```

> Guarda **contraseña y sal** fuera del VPS. Sin ellas los archivos remotos son irrecuperables, incluso con la clave de B2. Compruébalas con `rclone config show midi-crypt`.

**Paso 5. Ejecutar el backup con copia remota**

```bash
BACKUP_ENV=0 RCLONE_REMOTE=midi-crypt:midi ./backup_midi.sh
```

En el log debe aparecer `Copia remota OK: midi-crypt:midi`. Verifica:

```bash
rclone ls midi-crypt:midi/db
rclone ls midi-crypt:midi/files
```

**Paso 6. Programar en aaPanel**

```bash
BACKUP_ENV=0 RCLONE_REMOTE=midi-crypt:midi RCLONE_RETENTION_DAYS=190 \
  bash /www/wwwroot/AI-T4/scripts/backup_midi.sh >> /www/backup/midi/cron.log 2>&1
```

`RCLONE_RETENTION_DAYS=190` deja unos seis meses de copias diarias en el remoto. El borrado es acotado (H-08): solo elimina los patrones `midi-*.db.gz`, `project-*.tar.gz`, `config-*.tar.gz*`, `repo-*.bundle` y `checksums-*.sha256` de sus carpetas, así que puede compartir remoto con CEMJR (`cemjr_*`) sin borrar sus copias. Si se omite la variable, el remoto crece sin límite.

**Paso 7. Restaurar desde el remoto**

```bash
mkdir -p /tmp/restore-db
rclone copy midi-crypt:midi/db /tmp/restore-db --include "midi-20261129-*.db.gz"
gunzip -c /tmp/restore-db/midi-20261129-*.db.gz > /tmp/midi-restore.db
sqlite3 /tmp/midi-restore.db 'PRAGMA integrity_check;'
```

**Paso 8. Inmutabilidad (nivel 3-2-1-1-0)**

Un `rm -rf` como root o un ransomware también puede borrar el remoto si usa las mismas credenciales. Para cerrarlo:

- crear el bucket con **Object Lock** habilitado (B2 y R2 lo permiten, pero solo al crear el bucket) y fijar una retención de 30 días;
- o activar versionado en el bucket y una regla de ciclo de vida;
- o usar una credencial de escritura separada, sin permiso de borrado.

Ninguna de estas capas sustituye la prueba de restauración: se sigue haciendo el ensayo mensual de la sección 7.

### 6.3 Cloudflare R2 (proveedor elegido)

Se eligió R2 por tres razones concretas: **egress sin coste** (descargar el respaldo el día del desastre no cuesta), 10 GB gratuitos —muy por encima de los ~200 MB que ocupa un semestre— y ser un proveedor **distinto del VPS**, que es lo que exige la regla 3-2-1. Requiere método de pago en la cuenta, aunque dentro del límite no cobra.

**Paso 1. Crear el bucket**

1. `dash.cloudflare.com` → **R2** → *Create bucket*.
2. Nombre: `midi-backups`.
3. Ubicación: *Automatic* (o la jurisdicción más cercana).
4. Sin acceso público.

> Si el bucket se crea en una jurisdicción específica (UE, etc.), el endpoint cambia; anótalo del panel.

**Paso 2. Crear el token de API**

**R2 → Manage R2 API Tokens → Create API Token**:

- Token name: `midi-vps`
- Permissions: **Object Read & Write**
- Specify bucket: `midi-backups`
- TTL: *Forever*

Copia **Access Key ID** y **Secret Access Key** (la segunda solo se muestra una vez) y guárdalas en el gestor de contraseñas. El **Account ID** aparece en la columna derecha del panel de R2 y forma parte del endpoint.

**Paso 3. Configurar rclone**

```bash
rclone config
# n) New remote
# name> r2
# Storage> s3            (Amazon S3 Compliant Storage Providers)
# provider> Cloudflare R2
# access_key_id> <Access Key ID>
# secret_access_key> <Secret Access Key>
# region> auto
# endpoint> https://<ACCOUNT_ID>.r2.cloudflarestorage.com
# acl> private
# advanced config> n
# y) guardar
```

**Paso 4. Probar**

```bash
rclone lsd r2:
echo ok > /tmp/rclone-test.txt
rclone copy /tmp/rclone-test.txt r2:midi-backups
rclone ls r2:midi-backups
```

**Paso 5. Cifrar el destino**

Igual que en el paso 4 de la sección anterior, pero apuntando a R2:

```bash
rclone config
# n) New remote
# name> midi-crypt
# Storage> crypt
# remote> r2:midi-backups
# password> genera y guarda
# salt> genera y guarda
```

**Paso 6. Ejecutar y programar**

```bash
BACKUP_ENV=0 RCLONE_REMOTE=midi-crypt:midi ./backup_midi.sh
rclone ls midi-crypt:midi/db
```

Comando para la tarea de aaPanel:

```bash
BACKUP_ENV=0 RCLONE_REMOTE=midi-crypt:midi RCLONE_RETENTION_DAYS=190 \
  bash /www/wwwroot/AI-T4/scripts/backup_midi.sh >> /www/backup/midi/cron.log 2>&1
```

**Errores frecuentes**

| Síntoma | Causa | Solución |
|---|---|---|
| `403 Forbidden` | El token no incluye el bucket | Repetir el token con *Specify bucket* |
| `404` o `NoSuchBucket` | Endpoint incompleto | Incluir el Account ID completo en la URL |
| `region` inválida | R2 no usa regiones S3 | Poner `auto` |
| Intenta crear el bucket | Token sin permisos de administración | Añadir `--s3-no-check-bucket` al comando de rclone |

**Inmutabilidad en R2.** R2 no permite tokens "sin borrado": un token *Object Read & Write* puede borrar. Por eso la capa "1" de 3-2-1-1-0 depende de **Object Lock** (si tu cuenta lo tiene disponible, se habilita al crear el bucket) o de una copia local adicional. Es un límite real y conviene declararlo así en la defensa en lugar de dar por hecho que el remoto es inmutable.

## 7. Verificación mensual

1. Restaurar el backup más reciente en staging.
2. Ejecutar `PRAGMA integrity_check` y `PRAGMA foreign_key_check`.
3. Arrancar el servicio y probar `/`, `/orientar` y `GET /auditoria`.
4. Medir el tiempo de restauración.
5. Registrar el resultado y corregir el script si falla.

## 8. Usuario no root

En este VPS el componente **no** corre como `www`: el programa `chatbotfastapi` de Supervisor tiene `user=root`. El instalador y aaPanel también usan root. `deploy/install-midi-service.sh` y `docs/05` describen la configuración objetivo (`systemd`, `User=www`), no la actual; hay que alinearlas antes de la defensa. Para reducir privilegios:

- crear un usuario administrador con `sudo` y desactivar el acceso SSH directo de `root`;
- usar ese usuario para desplegar y para las tareas de aaPanel;
- cambiar `user=root` por `user=www` en `/www/server/panel/plugin/supervisor/profile/chatbotfastapi.ini` y reiniciar el programa; comprobar antes que `venv/`, `storage/` y `knowledge/` pertenecen a `www`;
- mantener el componente con usuario `www` (`User=www` en systemd o `user=www` en Supervisor);
- restringir `/www/wwwroot/AI-T4/.env` a `600` y el directorio de backups a `700`;
- documentar cómo recuperar el acceso si se bloquea el usuario.
