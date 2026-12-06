#!/usr/bin/env bash
#
# Respaldo de MIDI (componente IA / FastAPI + SQLite) para VPS con aaPanel.
#
# Respalda:
#   - storage/midi.db con `sqlite3 .backup` (consistente en caliente).
#   - Codigo del proyecto en tar.gz (sin .venv, cache, bases ni .env).
#   - Git: bundle --all (incluye refs/stash), estado y parches sin commit.
#   - .env (opcional), unidad systemd y configuración de Supervisor, cifrados
#     con gpg si BACKUP_GPG_RECIPIENT esta definido.
#   - Huellas SHA-256 y rotacion GFS (14 diarios, 8 semanales, 6 mensuales).
#   - Copia remota opcional con rclone, verificada con --checksum.
#
# Uso:
#   sudo bash /ruta/al/AI-T4/scripts/backup_midi.sh
#
# APP_DIR se detecta solo como la carpeta padre de este script (funciona igual
# en /opt/AI-T4 o en /www/wwwroot/AI-T4).
#
# Variables (opcionales):
#   APP_DIR               Ruta del proyecto      (default: carpeta padre del script)
#   BACKUP_DIR            Destino de respaldos   (default: /www/backup/midi)
#   DB_PATH               Base SQLite            (default: $APP_DIR/storage/midi.db)
#   SERVICE_NAME          Unidad systemd         (default: midi)
#   RETENTION_DAYS        Dias de copias diarias (default: 14)
#   BACKUP_DOTGIT         1 = respaldar .git entero (default: 0)
#   BACKUP_ENV            1 = incluir .env en la copia de config (default: 1)
#   RCLONE_REMOTE         Destino rclone, ej. b2:midi-backups/midi (default: vacio)
#   RCLONE_RETENTION_DAYS Dias a conservar en el remoto; vacio = no borrar (default: vacio)
#   BACKUP_GPG_RECIPIENT  Clave publica gpg para cifrar config (default: vacio)
#
set -Eeuo pipefail
umask 077   # los artefactos nacen 600 y los directorios 700, sin depender de chmod

# cron arranca con un PATH minimo (/usr/bin:/bin) y rclone suele vivir en
# /usr/local/bin. Se fija un PATH explicito para que el script funcione igual
# a mano que programado.
export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin:${PATH:-}"

APP_DIR="${APP_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
BACKUP_DIR="${BACKUP_DIR:-/www/backup/midi}"
DB_PATH="${DB_PATH:-$APP_DIR/storage/midi.db}"
SERVICE_NAME="${SERVICE_NAME:-midi}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
BACKUP_DOTGIT="${BACKUP_DOTGIT:-0}"
BACKUP_ENV="${BACKUP_ENV:-1}"
RCLONE_REMOTE="${RCLONE_REMOTE:-}"
RCLONE_RETENTION_DAYS="${RCLONE_RETENTION_DAYS:-}"
LOCK_FILE="/tmp/midi-backup.lock"
STAMP="$(date +%Y%m%d-%H%M%S)"
LOG="$BACKUP_DIR/backup.log"

DIRS=("$BACKUP_DIR" "$BACKUP_DIR/db" "$BACKUP_DIR/files" "$BACKUP_DIR/config" "$BACKUP_DIR/git")
mkdir -p "${DIRS[@]}"
chmod 700 "${DIRS[@]}" 2>/dev/null || true

exec 9>"$LOCK_FILE"
if ! flock -n 9; then
  echo "[$(date -Is)] Ya hay un backup en curso; se omite esta ejecucion" >>"$LOG"
  exit 1
fi

log() { echo "[$(date -Is)] $*" | tee -a "$LOG"; }
fail() { log "ERROR: $*"; exit 1; }

command -v sqlite3 >/dev/null 2>&1 || fail "falta sqlite3 (apt install -y sqlite3)"
[ -d "$APP_DIR" ] || fail "no existe APP_DIR=$APP_DIR"
[ -f "$DB_PATH" ] || fail "no existe la base $DB_PATH"

log "Inicio de backup (STAMP=$STAMP, APP_DIR=$APP_DIR)"

# 1. SQLite: copia consistente en caliente y verificacion de integridad.
TMP_DB="$BACKUP_DIR/db/midi-$STAMP.db"
rm -f "$TMP_DB"
sqlite3 "$DB_PATH" ".backup '$TMP_DB'"

INTEGRITY="$(sqlite3 "$TMP_DB" 'PRAGMA integrity_check;')"
if [ "$INTEGRITY" != "ok" ]; then
  rm -f "$TMP_DB"
  fail "integrity_check devolvio: $INTEGRITY"
fi

FK_CHECK="$(sqlite3 "$TMP_DB" 'PRAGMA foreign_key_check;')"
if [ -n "$FK_CHECK" ]; then
  rm -f "$TMP_DB"
  fail "foreign_key_check devolvio filas: $FK_CHECK"
fi

gzip -9 "$TMP_DB"
log "SQLite OK: $TMP_DB.gz"

# 2. Codigo y datos del componente, sin secretos ni bases.
tar -C "$APP_DIR" -czf "$BACKUP_DIR/files/project-$STAMP.tar.gz" \
  --exclude='.venv' \
  --exclude='venv' \
  --exclude='__pycache__' \
  --exclude='.pytest_cache' \
  --exclude='*.pyc' \
  --exclude='.env' \
  --exclude='storage/*.db' \
  --exclude='storage/*.db-wal' \
  --exclude='storage/*.db-shm' \
  --exclude='storage/*.db-journal' \
  --exclude='storage/debug_ia' \
  --exclude='storage/backups' \
  --exclude='.git' \
  .
log "Archivos OK: $BACKUP_DIR/files/project-$STAMP.tar.gz"

# 2.1 Git: historial, ramas, stash y cambios sin commit.
if [ -d "$APP_DIR/.git" ] && command -v git >/dev/null 2>&1; then
  git -C "$APP_DIR" bundle create "$BACKUP_DIR/git/repo-$STAMP.bundle" --all
  git -C "$APP_DIR" stash list > "$BACKUP_DIR/git/stash-$STAMP.txt" 2>/dev/null || true
  git -C "$APP_DIR" status --porcelain=v1 > "$BACKUP_DIR/git/status-$STAMP.txt" 2>/dev/null || true
  git -C "$APP_DIR" diff > "$BACKUP_DIR/git/unstaged-$STAMP.patch" 2>/dev/null || true
  git -C "$APP_DIR" diff --cached > "$BACKUP_DIR/git/staged-$STAMP.patch" 2>/dev/null || true

  if git -C "$APP_DIR" status --porcelain 2>/dev/null | grep -qE '^(UU|AA|DD|AU|UA|DU|UD)'; then
    log "ADVERTENCIA: hay conflictos Git sin resolver; el backup no es un release limpio"
  fi

  if [ "$BACKUP_DOTGIT" = "1" ]; then
    tar -C "$APP_DIR" -czf "$BACKUP_DIR/git/dotgit-$STAMP.tar.gz" .git
    log "Git completo OK: $BACKUP_DIR/git/dotgit-$STAMP.tar.gz"
  fi

  log "Git OK: $BACKUP_DIR/git/repo-$STAMP.bundle"
else
  log "ADVERTENCIA: no hay .git en $APP_DIR; se omite el respaldo Git"
fi

# 3. Configuracion sensible: .env, unidad systemd y Supervisor.
#    El componente puede correr bajo systemd (midi.service) o bajo Supervisor
#    (plugin de aaPanel); se respalda lo que exista, sin fallar si falta uno.
CONFIG_TMP="$BACKUP_DIR/config/config-$STAMP"
mkdir -p "$CONFIG_TMP"

if [ "$BACKUP_ENV" = "1" ]; then
  cp "$APP_DIR/.env" "$CONFIG_TMP/.env" 2>/dev/null || log "ADVERTENCIA: no se pudo copiar $APP_DIR/.env"
else
  log "AVISO: BACKUP_ENV=0; el .env no se respalda (las claves se guardan fuera del VPS)"
fi

if [ -f "/etc/systemd/system/$SERVICE_NAME.service" ]; then
  cp "/etc/systemd/system/$SERVICE_NAME.service" "$CONFIG_TMP/$SERVICE_NAME.service"
  log "Unidad systemd OK: $SERVICE_NAME.service"
else
  log "AVISO: no existe /etc/systemd/system/$SERVICE_NAME.service (normal si corre bajo Supervisor)"
fi

mkdir -p "$CONFIG_TMP/supervisor"
SUPERVISOR_ENCONTRADO=0
# aaPanel guarda los programas en plugin/supervisor/profile/*.ini y el demonio
# en /etc/supervisor. Se copian solo *.ini, *.conf y *.pid para no arrastrar
# los logs del plugin (hasta 2 MB por programa).
for d in /etc/supervisor /etc/supervisord.d \
         /www/server/panel/plugin/supervisor \
         /www/server/panel/plugin/supervisor/profile; do
  [ -d "$d" ] || continue
  find "$d" -maxdepth 2 -type f \( -name '*.ini' -o -name '*.conf' -o -name '*.pid' \) -print0 2>/dev/null |
    while IFS= read -r -d '' f; do
      rel="${f#/}"
      mkdir -p "$CONFIG_TMP/supervisor/$(dirname "$rel")"
      cp "$f" "$CONFIG_TMP/supervisor/$rel" 2>/dev/null || true
    done
  SUPERVISOR_ENCONTRADO=1
done

# supervisorctl puede no estar en PATH si el plugin de aaPanel usa su propio venv.
SUPERVISORCTL=""
for c in supervisorctl /www/server/panel/pyenv/bin/supervisorctl /usr/bin/supervisorctl; do
  if command -v "$c" >/dev/null 2>&1; then
    SUPERVISORCTL="$c"
    break
  fi
done

if [ -n "$SUPERVISORCTL" ]; then
  "$SUPERVISORCTL" status > "$CONFIG_TMP/supervisor-status.txt" 2>&1 || true
  log "Supervisor OK: configuracion y estado copiados ($SUPERVISORCTL)"
elif [ "$SUPERVISOR_ENCONTRADO" = "1" ]; then
  log "Supervisor OK: configuracion copiada, sin supervisorctl para el estado en vivo"
else
  log "AVISO: no se encontro configuracion de Supervisor"
fi

tar -C "$BACKUP_DIR/config" -czf "$CONFIG_TMP.tar.gz" "$(basename "$CONFIG_TMP")"
chmod 600 "$CONFIG_TMP.tar.gz" 2>/dev/null || true
rm -rf "$CONFIG_TMP"

if command -v gpg >/dev/null 2>&1 && [ -n "${BACKUP_GPG_RECIPIENT:-}" ]; then
  gpg --batch --yes --trust-model always --encrypt \
    --recipient "$BACKUP_GPG_RECIPIENT" "$CONFIG_TMP.tar.gz"
  rm -f "$CONFIG_TMP.tar.gz"
  log "Configuracion cifrada OK: $CONFIG_TMP.tar.gz.gpg"
else
  log "Configuracion OK: $CONFIG_TMP.tar.gz (sin cifrar; definir BACKUP_GPG_RECIPIENT para cifrar)"
fi

# 4. Huellas SHA-256 de lo generado, para verificar copia y restauracion.
CHECKSUMS="$BACKUP_DIR/checksums-$STAMP.sha256"
: >"$CHECKSUMS"
(
  cd "$BACKUP_DIR"
  for f in "db/midi-$STAMP.db.gz" \
           "files/project-$STAMP.tar.gz" \
           "git/repo-$STAMP.bundle" \
           "config/config-$STAMP.tar.gz" \
           "config/config-$STAMP.tar.gz.gpg"; do
    [ -f "$f" ] && sha256sum "$f"
  done
) >>"$CHECKSUMS" 2>/dev/null || true
chmod 600 "$CHECKSUMS" 2>/dev/null || true
log "Huellas SHA-256 OK: $CHECKSUMS"

# 5. Copia fuera del VPS, opcional. Cada artefacto se copia de forma explicita
#    (no se usa un include global) y --checksum verifica el contenido.
REMOTO_ESTADO="omitido"
if [ -n "$RCLONE_REMOTE" ] && command -v rclone >/dev/null 2>&1; then
  REMOTO_ESTADO="ok"
  log "Copia remota iniciada: $RCLONE_REMOTE"
  copiar_remoto() {
    if ! rclone copy "$1" "$2" --include "$3" --checksum; then
      REMOTO_ESTADO="fallo"
      log "ERROR: fallo al copiar $3 a $2"
    fi
  }
  copiar_remoto "$BACKUP_DIR/db"     "$RCLONE_REMOTE/db"     "midi-$STAMP.db.gz"
  copiar_remoto "$BACKUP_DIR/files"  "$RCLONE_REMOTE/files"  "project-$STAMP.tar.gz"
  copiar_remoto "$BACKUP_DIR/config" "$RCLONE_REMOTE/config" "config-$STAMP.tar.gz*"
  copiar_remoto "$BACKUP_DIR/git"    "$RCLONE_REMOTE/git"    "*$STAMP*"
  copiar_remoto "$BACKUP_DIR"        "$RCLONE_REMOTE"        "checksums-$STAMP.sha256"

  if [ "$REMOTO_ESTADO" = "ok" ]; then
    log "Copia remota OK: $RCLONE_REMOTE"
  fi

  if [ -n "$RCLONE_RETENTION_DAYS" ]; then
    # H-08: borrado acotado por carpeta y patron. Nunca se borra el prefijo
    # remoto completo, para no tocar respaldos de otros sistemas que compartan
    # el mismo remoto.
    if [[ "$RCLONE_REMOTE" == *:?* ]]; then
      borrar_remoto() {
        local carpeta="$1" patron="$2"
        if ! rclone delete "$RCLONE_REMOTE/$carpeta" --include "$patron" \
             --min-age "${RCLONE_RETENTION_DAYS}d"; then
          log "ADVERTENCIA: fallo la retencion remota en $carpeta"
        fi
      }
      borrar_remoto "db"     "midi-*.db.gz"
      borrar_remoto "files"  "project-*.tar.gz"
      borrar_remoto "config" "config-*.tar.gz*"
      borrar_remoto "git"    "repo-*.bundle"
      if ! rclone delete "$RCLONE_REMOTE" --max-depth 1 \
           --include "checksums-*.sha256" --min-age "${RCLONE_RETENTION_DAYS}d"; then
        log "ADVERTENCIA: fallo la retencion remota de checksums"
      fi
      log "Retencion remota aplicada: ${RCLONE_RETENTION_DAYS} dias (solo artefactos MIDI)"
    else
      log "ADVERTENCIA: retencion remota omitida; RCLONE_REMOTE debe ser remoto:ruta/dedicada"
    fi
  fi
elif [ -n "$RCLONE_REMOTE" ]; then
  REMOTO_ESTADO="fallo"
  log "ADVERTENCIA: RCLONE_REMOTE definido pero rclone no esta instalado"
fi

# 6. Rotacion GFS: el backup del domingo pasa a semanal y el del dia 1 a mensual.
#    Se usan enlaces duros: la copia semanal/mensual no ocupa espacio extra y
#    sobrevive a la purga diaria porque comparte el inodo.
gfs_copiar() {
  local destino="$1"
  mkdir -p "$destino"
  chmod 700 "$destino" 2>/dev/null || true
  for f in "$BACKUP_DIR/db/midi-$STAMP.db.gz" \
           "$BACKUP_DIR/files/project-$STAMP.tar.gz" \
           "$BACKUP_DIR/git/repo-$STAMP.bundle" \
           "$BACKUP_DIR/config/config-$STAMP.tar.gz" \
           "$BACKUP_DIR/config/config-$STAMP.tar.gz.gpg" \
           "$BACKUP_DIR/checksums-$STAMP.sha256"; do
    [ -f "$f" ] && ln -f "$f" "$destino/$(basename "$f")" 2>/dev/null || true
  done
}

if [ "$(date +%u)" = "7" ]; then
  gfs_copiar "$BACKUP_DIR/weekly"
  log "Rotacion semanal OK (domingo)"
fi

if [ "$(date +%d)" = "01" ]; then
  gfs_copiar "$BACKUP_DIR/monthly"
  log "Rotacion mensual OK (dia 1)"
fi

# 7. Retencion: 14 diarios, 8 semanales, 6 mensuales (ver docs/07).
find "$BACKUP_DIR/db"      -type f -name 'midi-*.db.gz'     -mtime +"$RETENTION_DAYS" -delete
find "$BACKUP_DIR/files"   -type f -name 'project-*.tar.gz' -mtime +"$RETENTION_DAYS" -delete
find "$BACKUP_DIR/config"  -type f -name 'config-*.tar.gz*' -mtime +"$RETENTION_DAYS" -delete
find "$BACKUP_DIR/git"     -type f                          -mtime +"$RETENTION_DAYS" -delete
find "$BACKUP_DIR"         -maxdepth 1 -type f -name 'checksums-*.sha256' -mtime +"$RETENTION_DAYS" -delete
find "$BACKUP_DIR/weekly"  -type f -mtime +56  -delete 2>/dev/null || true
find "$BACKUP_DIR/monthly" -type f -mtime +190 -delete 2>/dev/null || true

if [ "$REMOTO_ESTADO" = "fallo" ]; then
  log "Backup local terminado, pero la copia remota fallo"
  exit 1
fi

log "Backup terminado"
