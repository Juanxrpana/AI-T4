#!/usr/bin/env bash
#
# Respaldo de MIDI (componente IA / FastAPI + SQLite) para VPS con aaPanel.
#
# Respalda:
#   - storage/midi.db con `sqlite3 .backup` (consistente en caliente).
#   - Codigo del proyecto en tar.gz (sin .venv, cache, bases ni .env).
#   - Git: bundle --all (incluye refs/stash), estado y parches sin commit.
#   - .env y la unidad systemd, cifrados con gpg si BACKUP_GPG_RECIPIENT esta definido.
#   - Huellas SHA-256 y rotacion GFS (14 diarios, 8 semanales, 6 mensuales).
#   - Copia remota opcional con rclone.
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
#   RCLONE_REMOTE         Destino rclone, ej. gdrive:backups/midi (default: vacio)
#   BACKUP_GPG_RECIPIENT  Clave publica gpg para cifrar config (default: vacio)
#
set -Eeuo pipefail

APP_DIR="${APP_DIR:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
BACKUP_DIR="${BACKUP_DIR:-/www/backup/midi}"
DB_PATH="${DB_PATH:-$APP_DIR/storage/midi.db}"
SERVICE_NAME="${SERVICE_NAME:-midi}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
BACKUP_DOTGIT="${BACKUP_DOTGIT:-0}"
RCLONE_REMOTE="${RCLONE_REMOTE:-}"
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

# 3. Configuracion sensible: .env y unidad systemd.
CONFIG_TMP="$BACKUP_DIR/config/config-$STAMP"
mkdir -p "$CONFIG_TMP"
cp "$APP_DIR/.env" "$CONFIG_TMP/.env" 2>/dev/null || log "ADVERTENCIA: no se pudo copiar $APP_DIR/.env"
cp "/etc/systemd/system/$SERVICE_NAME.service" "$CONFIG_TMP/$SERVICE_NAME.service" 2>/dev/null \
  || log "ADVERTENCIA: no se encontro la unidad $SERVICE_NAME.service"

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

# 5. Copia fuera del VPS, opcional.
if [ -n "$RCLONE_REMOTE" ] && command -v rclone >/dev/null 2>&1; then
  rclone copy "$BACKUP_DIR" "$RCLONE_REMOTE" \
    --include "**/$STAMP*" \
    --log-file "$LOG" \
    --log-level INFO
  log "Copia remota OK: $RCLONE_REMOTE"
elif [ -n "$RCLONE_REMOTE" ]; then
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
           "$BACKUP_DIR/config/config-$STAMP.tar.gz.gpg"; do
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

log "Backup terminado"
