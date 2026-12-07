# Operación en el VPS: chequeos, dominios aprendidos y SQLite

* **Fecha:** 2026-12-03
* **Alcance:** verificación operativa de MIDI en el VPS, diagnóstico del aprendizaje automático de dominios y acceso a `storage/midi.db`.
* **Supuestos:** proyecto en `/www/wwwroot/AI-T4`; Supervisor de aaPanel con el programa `chatbotfastapi` o systemd con `midi.service`; SQLite en `storage/midi.db`.
* **Relacionados:** [`06-backups-aaPanel.md`](./06-backups-aaPanel.md), [`07-justificacion-backups.md`](./07-justificacion-backups.md), [`EGM.md`](../EGM.md), [`storage/EGM.md`](../storage/EGM.md), [`scripts/EGM.md`](../scripts/EGM.md).

## 1. Qué chequear en el VPS

### 1.1 Servicio y logs

```bash
cd /www/wwwroot/AI-T4

# Supervisor de aaPanel (caso documentado en docs/06)
sudo /www/server/panel/pyenv/bin/supervisorctl status
sudo /www/server/panel/pyenv/bin/supervisorctl tail -f chatbotfastapi:chatbotfastapi_00 stderr
sudo /www/server/panel/pyenv/bin/supervisorctl tail -f chatbotfastapi:chatbotfastapi_00 stdout

# systemd (instalador deploy/)
systemctl status midi --no-pager
journalctl -u midi -n 200 --no-pager
journalctl -u midi -f
```

Busca errores de arranque, `database is locked`, `503`, `Traceback` y, sobre todo:

```bash
... | grep -Ei 'dominio aprendido|no se pudo|traceback|error|database is locked|503'
```

### 1.2 Salud del servicio

```bash
curl -s http://127.0.0.1:8000/ | python3 -m json.tool
curl -s http://127.0.0.1:8000/salud | python3 -m json.tool
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/docs
```

En `/salud` revisa `ok`, `foreign_key_check` vacío, `kb_version` activa, `validaciones_pendientes` y `propuestas_pendientes`.

### 1.3 `.env` y ruta de SQLite

```bash
cd /www/wwwroot/AI-T4

# Nombres y valores no secretos
grep -E '^(PROVEEDOR_IA|PROVEEDORES_FALLBACK|SQLITE_PATH|PHP_BASE_URL|MODELO_)=' .env

# Confirmar que las claves existen, sin imprimirlas
grep -E '^(API_KEY_COMPARTIDA|OPENCODE_API_KEY|GEMINI_API_KEY)=' .env \
  | sed 's/=.*/=<oculto>/'
```

Si `SQLITE_PATH` no aparece en `.env`, se usa el valor por defecto `storage/midi.db` relativo al directorio de trabajo (`/www/wwwroot/AI-T4`). Confirma que la ruta efectiva sea esa o una absoluta correcta.

### 1.4 Archivo SQLite y permisos

```bash
ls -lh storage/midi.db*
stat -c '%U:%G %a %n' storage storage/midi.db

# Ajusta el usuario si el servicio no corre como root
sudo -u www test -w storage && echo "www puede escribir storage" || echo "www NO puede escribir storage"
```

Si el servicio corre como `www` y el archivo pertenece a `root`, la escritura falla.

### 1.5 Migraciones y KB

```bash
sqlite3 -header -column storage/midi.db \
  "SELECT version, aplicada_en FROM schema_migrations ORDER BY version;"

sqlite3 -header -column storage/midi.db \
  "SELECT id, clave, nombre, origen, activo, min_preguntas, max_preguntas
   FROM dominio ORDER BY id;"

sqlite3 -header -column storage/midi.db \
  "SELECT * FROM config_aprendizaje;"

sqlite3 -header -column storage/midi.db \
  "SELECT id, descripcion, autor, activa, creada_en
   FROM kb_version ORDER BY id DESC LIMIT 5;"
```

Si `dominio.origen` no existe, la migración `004` no se aplicó.

### 1.6 Dominios aprendidos

```bash
sqlite3 -header -column storage/midi.db \
  "SELECT a.id, d.clave, d.nombre, a.estado, a.confianza, a.creada_en
   FROM dominio_aprendido a
   JOIN dominio d ON d.id = a.dominio_id
   ORDER BY a.id DESC LIMIT 10;"
```

Por API:

```bash
KEY=$(awk -F= '/^API_KEY_COMPARTIDA=/{print $2}' .env)

curl -s -H "X-API-Key: $KEY" \
  http://127.0.0.1:8000/dominios/aprendidos | python3 -m json.tool
```

### 1.7 Estado de las últimas conversaciones

```bash
sqlite3 -header -column storage/midi.db \
  "SELECT session_id, actualizada_en,
          json_extract(estado_json,'$.preguntas_generales') AS preguntas,
          json_extract(estado_json,'$.dominios_aprendidos') AS aprendidos,
          json_extract(estado_json,'$.completo') AS completo
   FROM sesiones
   ORDER BY actualizada_en DESC LIMIT 10;"
```

Si `json_extract` no está disponible:

```bash
sqlite3 -header -column storage/midi.db \
  "SELECT session_id, actualizada_en, estado_json
   FROM sesiones ORDER BY actualizada_en DESC LIMIT 5;"
```

### 1.8 PHP

```bash
# En el .env de CEMJR
grep -E '^(IA_API_URL|API_KEY_IA)=' /ruta/al/cemjr/.env | sed 's/=.*/=<oculto>/'
```

Verifica que:

- `IA_API_URL` apunte a `http://127.0.0.1:8000/orientar`.
- `API_KEY_IA` sea exactamente igual a `API_KEY_COMPARTIDA` de FastAPI.
- El proxy PHP envíe `X-Usuario-Id`, `X-Usuario-Rol` y `X-Usuario-Nombre`.

### 1.9 Backups, disco y seguridad

```bash
df -h
crontab -l | grep -i midi
ls -lh /www/backup/midi/db | tail
tail -n 50 /www/backup/midi/backup.log
cd /www/backup/midi && sha256sum -c checksums-*.sha256

# Debe escuchar solo en localhost
ss -ltnp | grep 8000
```

## 2. Por qué no se crean los dominios aprendidos

El aprendizaje automático no es determinista: depende de que el modelo devuelva un bloque `dominio_aprendido` al final de una entrevista general. Si el modelo no lo devuelve, `construir_candidato()` devuelve `None` y **no deja error visible**.

Condiciones que deben cumplirse:

1. El flujo debe ser **general**, no un cuestionario de un dominio existente.
2. Deben hacerse al menos `min_preguntas` preguntas generales (por defecto **3**; el flujo general cierra a las 5 o antes si el usuario pide cerrar).
3. La respuesta final debe ser `orientacion`, `derivar` o `catalogo`.
4. El modelo debe incluir `dominio_aprendido` como objeto, no `null`.
5. El motivo debe ser clínico y pasar `alcance.clasificar()` y `guard.detectar_benigno()`.
6. El nombre debe tener entre 3 y 60 caracteres, no ser genérico y aportar al menos 2 palabras clínicas.
7. La especialidad no puede ser `Consulta General`, `cita` ni `agenda`; debe ser una especialidad médica real.
8. Las palabras clave deben aportar al menos 2 términos clínicos.
9. No debe duplicar la cobertura de un dominio existente por encima de `similitud_duplicado` (0.65).
10. `config_aprendizaje.activo` debe ser `1`.
11. La migración `004` debe estar aplicada y SQLite debe aceptar escrituras.

> **Importante:** `POST /conocimiento` **no crea dominios nuevos**. Solo crea propuestas de ejemplos/palabras para dominios existentes. Para un dominio nuevo no hay endpoint; la vía es el flujo general o el script de la sección 3.2.

El cierre se fuerza a las 5 preguntas, cuando el usuario escribe una orden de cierre (`finalizaron las preguntas`, `ya terminé`, `cierra`, etc.) o cuando el modelo concluye antes con al menos 3 respuestas. En los tres casos se pide `dominio_aprendido`.

## 3. Cómo forzar la creación de un dominio

### 3.1 Probar el flujo real por API

Esto evita PHP y CSRF. Usa una sesión nueva y 6 mensajes: el primero inicia y los otros 5 responden.

```bash
cd /www/wwwroot/AI-T4
KEY=$(awk -F= '/^API_KEY_COMPARTIDA=/{print $2}' .env)
SESSION="demo-$(date +%s)"

send() {
  curl -s -X POST http://127.0.0.1:8000/orientar \
    -H "Content-Type: application/json" \
    -H "X-API-Key: $KEY" \
    $(python3 scripts/firma_headers.py 1 admin) \
    -d "{\"consulta\":\"$1\",\"session_id\":\"$SESSION\",\"peticion_id\":\"$SESSION-$(date +%s%N)\"}" \
    | python3 -m json.tool
}

send "me duele el oído derecho desde ayer"
send "sí, me duele más al tragar"
send "no tengo fiebre"
send "no he tenido secreción"
send "no he tomado antibióticos"
send "no tengo mareos"
```

Después:

```bash
curl -s -H "X-API-Key: $KEY" \
  http://127.0.0.1:8000/dominios/aprendidos | python3 -m json.tool
```

Puedes facilitar el filtro:

```bash
sqlite3 storage/midi.db \
  "UPDATE config_aprendizaje SET valor='2' WHERE clave='min_preguntas';"

sqlite3 storage/midi.db \
  "UPDATE config_aprendizaje SET valor='0.90' WHERE clave='similitud_duplicado';"
```

No requiere reiniciar: `config()` lee la tabla en cada intento.

### 3.2 Forzar el dominio con un script

Esto se salta los filtros del modelo y crea el dominio directamente en las tablas correctas. Úsalo con datos controlados.

```bash
cd /www/wwwroot/AI-T4

# Usa el mismo usuario que corre el servicio.
# Si corre como www, cambia "sudo" por "sudo -u www".
PY=.venv/bin/python
[ -x "$PY" ] || PY=venv/bin/python3
[ -x "$PY" ] || PY=venv/bin/python

sudo "$PY" - <<'PY'
import asyncio
from storage import dominios_aprendidos
from storage.db import init_db

CANDIDATO = {
    "clave": "dolor_garganta_demo",
    "nombre": "Dolor de garganta",
    "motivo": "desde hace tres días me duele la garganta al tragar",
    "especialidades": ["Otorrinolaringología"],
    "palabras_clave": [
        "dolor de garganta",
        "me duele la garganta",
        "ardor al tragar",
    ],
    "senal_alarma": ["dificultad para respirar", "no puedo tragar"],
    "posibles_asociaciones": ["faringitis", "amigdalitis"],
    "a_descartar": ["absceso periamigdalino"],
    "pruebas": ["cultivo de exudado faríngeo"],
    "preguntas": [
        {"clave": "p1", "texto": "¿Desde cuándo te duele la garganta?"},
        {"clave": "p2", "texto": "¿Tienes fiebre o dificultad para tragar?"},
        {"clave": "p3", "texto": "¿Has notado placas o pus en la garganta?"},
    ],
    "ejemplos": ["me duele la garganta al tragar"],
    "min_preguntas": 3,
    "max_preguntas": 3,
}

async def main():
    await init_db()
    dominio_id = await dominios_aprendidos.registrar(
        CANDIDATO,
        consulta_id=None,
        evidencia_turno_id=None,
        generado_por="manual",
        confianza=1.0,
    )
    if dominio_id is None:
        print("No se creó: la clave ya existe o el candidato fue rechazado.")
        return
    await dominios_aprendidos.publicar(CANDIDATO)
    print(f"Dominio creado: id={dominio_id}, clave={CANDIDATO['clave']}")

asyncio.run(main())
PY
```

Reinicia para recargar la caché de la KB:

```bash
sudo /www/server/panel/pyenv/bin/supervisorctl restart chatbotfastapi
# o
sudo systemctl restart midi
```

Verifica:

```bash
cd /www/wwwroot/AI-T4
KEY=$(awk -F= '/^API_KEY_COMPARTIDA=/{print $2}' .env)

sqlite3 -header -column storage/midi.db \
  "SELECT id, clave, nombre, origen, activo
   FROM dominio WHERE clave='dolor_garganta_demo';"

curl -s -H "X-API-Key: $KEY" \
  http://127.0.0.1:8000/dominios/aprendidos | python3 -m json.tool
```

Revertir:

```bash
curl -s -X POST \
  -H "X-API-Key: $KEY" \
  -H "X-Usuario-Id: 1" \
  -H "X-Usuario-Rol: superadmin" \
  http://127.0.0.1:8000/dominios/dolor_garganta_demo/revertir
```

## 4. Cómo revisar SQLite desde el VPS

### 4.1 Terminal (recomendado)

```bash
# Debian/Ubuntu
sudo apt install -y sqlite3

# RHEL/AlmaLinux/CentOS
sudo yum install -y sqlite

cd /www/wwwroot/AI-T4
sqlite3 -readonly storage/midi.db
```

Dentro:

```sql
.tables
.schema dominio
.headers on
.mode column
SELECT id, clave, nombre, origen FROM dominio;
SELECT * FROM config_aprendizaje;
SELECT * FROM dominio_aprendido ORDER BY id DESC LIMIT 10;
.quit
```

O directamente:

```bash
sqlite3 -header -column storage/midi.db "SELECT * FROM dominio;"
```

### 4.2 Panel de aaPanel

aaPanel **no administra SQLite** como sí hace con MySQL/MariaDB. En “Databases” solo verás MariaDB/MySQL. Para SQLite necesitas terminal o una herramienta externa.

### 4.3 DB Browser for SQLite en tu PC

No copies `storage/midi.db` en caliente si el servicio está escribiendo; usa `.backup`:

```bash
cd /www/wwwroot/AI-T4
sudo sqlite3 storage/midi.db ".backup '/tmp/midi-snapshot.db'"
sudo chown $(id -u):$(id -g) /tmp/midi-snapshot.db
```

Descárgalo por SFTP/scp y ábrelo con **DB Browser for SQLite**.

### 4.4 `sqlite-web` con túnel SSH

En el VPS:

```bash
cd /www/wwwroot/AI-T4
.venv/bin/pip install sqlite-web
.venv/bin/sqlite_web -H 127.0.0.1 -p 8081 storage/midi.db
```

En tu PC:

```bash
ssh -L 8081:127.0.0.1:8081 usuario@tu-vps
```

Abre `http://127.0.0.1:8081`. No expongas el puerto 8081 a Internet.

### 4.5 VS Code Remote SSH

Con la extensión **SQLite Viewer** o **SQLite** puedes abrir `storage/midi.db` por SSH. Para escritura sigue siendo mejor el script o el terminal.

## 5. Orden recomendado

1. Revisar logs y `/salud`.
2. Confirmar migración `004` y `config_aprendizaje`.
3. Probar el flujo natural con los 6 mensajes y mirar `GET /dominios/aprendidos`.
4. Si no aparece, buscar en el log `Dominio no aprendido (session=...): <motivo>`; ahí se ve si faltó el bloque, la especialidad, el nombre o si fue duplicado.
5. Para demo, forzar con el script y reiniciar.
6. Inspeccionar SQLite con `sqlite3` o con un snapshot en DB Browser.

## 6. Identidad firmada PHP ↔ FastAPI (H-03/H-04)

Los endpoints privilegiados ya no confían en `X-Usuario-Rol`:

- `/validaciones` y `/propuestas`
- `/auditoria`
- `/dominios/aprendidos`
- `/dominios/{clave}/revertir`

Todos exigen **firma HMAC**. Sin firma responden `401`; con firma y rol no autorizado, `403`.

### Configuración

En el `.env` de FastAPI y en el `.env` de CEMJR debe existir el **mismo** valor:

```ini
IDENTITY_SECRET=una_cadena_larga_y_aleatoria
```

En FastAPI, opcionalmente:

```ini
REQUIERE_FIRMA_IDENTIDAD=true
```

Con `true`, también se exige firma en `/orientar`. `ControllerChat::identidadHeadersIA()` ya firma `/orientar` y `DELETE /memoria`.

### Cómo se calcula

```text
X-Usuario-Firma = HMAC-SHA256(IDENTITY_SECRET, "id|rol|ts")
```

`X-Usuario-Ts` va en segundos Unix y la ventana válida es de 300 s.

### Probar un endpoint privilegiado

El helper `scripts/firma_headers.py` genera los headers con la firma vigente:

```bash
curl -s http://127.0.0.1:8000/auditoria \
  -H "X-API-Key: $API_KEY" \
  $(python3 scripts/firma_headers.py 10 10) | python3 -m json.tool
```

Si cambias `IDENTITY_SECRET` en un lado y no en el otro, el chat puede seguir funcionando con `REQUIERE_FIRMA_IDENTIDAD=false`, pero los endpoints privilegiados devolverán `401` o `503`.

## 7. Restaurar solo la KB desde un backup

### 7.1 Localizar el backup

Local:

```bash
ls -lh /www/backup/midi/db | tail
```

Cloudflare R2 con rclone:

```bash
rclone listremotes
rclone lsf <remote>:/db/ | sort | tail -n 10
rclone copy <remote>:/db/midi-20261204-020001.db.gz /tmp/
```

Si lo descargaste desde el panel de Cloudflare, súbelo al VPS por SFTP a `/tmp/`.

### 7.2 Descomprimir y verificar

```bash
cd /www/wwwroot/AI-T4
gunzip -c /tmp/midi-20261204-020001.db.gz > /tmp/midi-backup.db

venv/bin/python3 - <<'PY'
import sqlite3
con = sqlite3.connect('/tmp/midi-backup.db')
print('integrity:', con.execute('PRAGMA integrity_check').fetchone()[0])
print('dominios:', con.execute('SELECT COUNT(*) FROM dominio').fetchone()[0])
for fila in con.execute('SELECT clave, nombre, origen FROM dominio ORDER BY id'):
    print(fila)
con.close()
PY
```

### 7.3 Restaurar

```bash
cd /www/wwwroot/AI-T4
/www/server/panel/pyenv/bin/supervisorctl stop chatbotfastapi:chatbotfastapi_00
venv/bin/python3 scripts/restaurar_kb.py --desde /tmp/midi-backup.db --fusionar
/www/server/panel/pyenv/bin/supervisorctl start chatbotfastapi:chatbotfastapi_00
```

Hay dos modos:

| Modo | Qué hace | Cuándo usarlo |
|---|---|---|
| `--fusionar` | Conserva la KB actual y **añade** los dominios que falten; remapea ids de las tablas hijas. | Recomendado: recuperar dominios perdidos sin borrar los que ya están. |
| sin flag | Borra las tablas de la KB y las reemplaza por el backup. | Volver exactamente al estado del backup. |

Con `--clave` puedes limitar la fusión a dominios concretos:

```bash
venv/bin/python3 scripts/restaurar_kb.py \
  --desde /tmp/midi-backup.db --fusionar \
  --clave dolor_de_oido \
  --clave cefalea_frontal_de_inicio_reciente
```

El script:

- Respalda la base actual en `storage/midi.db.antes-<fecha>`.
- Sin `--fusionar`: reemplaza `dominio*`, `kb_version*`, `dominio_aprendido` y `config_aprendizaje`.
- Con `--fusionar`: solo añade dominios ausentes y sus filas hijas.
- Conserva sesiones, mensajes, consultas, turnos, evidencia y auditoría.
- Repara claves foráneas que apunten a filas que no existan.

### 7.4 Verificar

```bash
curl -s http://127.0.0.1:8000/salud | python3 -m json.tool
```

O directamente:

```bash
sqlite3 storage/midi.db "SELECT clave, nombre, origen FROM dominio ORDER BY id;"
```

### 7.5 Si el backup es viejo

- El script copia solo las columnas que existan en ambos esquemas.
- Si el backup no tiene `config_aprendizaje` o `dominio_aprendido`, conserva las filas actuales y avisa.
- Si el backup no tiene `origen`, las filas restauradas quedan como `seed` por defecto.
