# Goldfish Review Report — Comprensión (Etapa 6)

**Objetivo:** `docs/08-auditoria-mantenimiento.md` (líneas 1-127)
**Revisor:** `egm-comprehension`
**Contexto:** `docs/09-plan-mantenimiento.md`

## Reviewer Status

| Reviewer | Estado |
| --- | --- |
| `egm-comprehension` | completed |

## What this proposes

El documento no propone una implementación: certifica el estado de una auditoría técnica y de mantenimiento mediante 16 hallazgos (H-01 a H-16), cada uno con módulo, evidencia, severidad y estado. Después contrasta el plan de mantenimiento de un compañero —centrado en el sistema PHP— con las necesidades del componente MIDI, y añade los registros M-009 a M-012, indicadores, un plan de capacitación, una matriz de trazabilidad hallazgo → acción → evidencia y una verificación final. Su función es servir como informe formal y lista de pendientes antes de la defensa, dejando explícito qué está resuelto en código, qué falta desplegar y qué no se ha probado.

## How the existing system works, per this document

El sistema es una aplicación clínica en PHP sobre Apache y MariaDB, con dos esquemas (`bd` y `segurity`), más un componente llamado MIDI construido en FastAPI que responde consultas orientativas apoyándose en una base SQLite. MIDI tiene dos capas de seguridad (`ai/alcance.py` y `ai/guard.py`) que clasifican peticiones como ataque o tema benigno, y una cola de validación donde un rol privilegiado revisa casos. PHP y FastAPI se autentican mutuamente con firmas HMAC-SHA256 sobre `id|rol|ts`, y el sistema guarda evidencia por consulta y turno. Los respaldos los ejecuta `scripts/backup_midi.sh` mediante copia completa de SQLite, checksums, rotación GFS, cifrado GPG opcional y réplica remota con `rclone`.

## Hallazgos

### 1. "MIDI" no se define — Severidad: Major
- **Alcance:** todo el documento.
- **Descripción:** es el sujeto central de la auditoría y nunca se define: no se dice qué significa la sigla, qué hace el componente ni dónde está su arquitectura. Tampoco se explica que sea FastAPI + SQLite; solo se deduce de §3.2 (línea 59).

### 2. Referencias sin enlace — Severidad: Major
- **Alcance:** líneas 6, 24-39, 106, 119.
- **Descripción:** `metodologia.md`, `docs/05`, `docs/06`, `docs/07`, `docs/02`, `docs/14`, `guia.md`, `REPASO.md`, `ai/EGM.md` y `storage/EGM.md` aparecen como código suelto, no como enlaces. §6 (línea 125) afirma que los enlaces están "sin roturas", pero el documento no enlaza casi ninguna fuente que definiría sus términos.

### 3. Vocabulario de estado no definido — Severidad: Major
- **Alcance:** columna Estado, líneas 24-39.
- **Descripción:** "Resuelto (código)", "Parcial", "En verificación" y "Contrastado" se usan sin convención declarada. El lector debe inferir que "resuelto (código)" significa "corregido pero no desplegado".

### 4. Modelo de seguridad H-03/H-04 sin explicar — Severidad: Major
- **Alcance:** líneas 26-27.
- **Descripción:** "Dos capas", "saneado final", "rol 10/superadmin" y el payload `id|rol|ts` no se explican: no se define qué hace cada capa, qué valores de rol existen, quién custodia `IDENTITY_SECRET` ni qué implica la ventana de 300 s. Los códigos 401/403 se mencionan sin decir qué respuesta ve el usuario.

### 5. Términos de datos y confianza sin definir — Severidad: Major
- **Alcance:** líneas 15-16, 62, 68, 77, 84-88.
- **Descripción:** `dominio`, `consulta`, `turno`, `evidencia_turno`, "candidatos", "validaciones", "bandas de confianza" y "`fallback` o `degradado`" no se definen. "Tablas separadas por tipo y FK a `dominio`" no permite reconstruir el esquema.

### 6. Respaldos sin precisión operativa — Severidad: Major
- **Alcance:** líneas 17, 29-31, 60-62, 78.
- **Descripción:** "GFS" nunca se expande ni se enlaza; "prefijo remoto exclusivo" se asume entendido; la ejecución "de las 02:00" no indica zona horaria ni quién la programa. H-06 deja dos opciones (`BACKUP_GPG_RECIPIENT` vs `BACKUP_ENV=0`) sin decir cuál se prefiere ni el impacto de cada una.

### 7. Migración de usuario en H-10 sin procedimiento — Severidad: Major
- **Alcance:** línea 33.
- **Descripción:** se afirma que el instalador ya usa `www` y que el VPS corre bajo Supervisor como root, pero no se describe la migración, la creación del usuario, los permisos ni el runbook citado ("`docs/06` sección 8" sin enlace).

### 8. Trazabilidad incompleta — Severidad: Major
- **Alcance:** líneas 112-120.
- **Descripción:** faltan H-11, H-15 y H-16. La fila H-03/H-04 asigna la capacitación a "Administración", mientras §4 la ubica en "Administrador / super usuario". La evidencia "Prueba 403/200" no indica endpoint ni caso.

### 9. H-15 circular — Severidad: Nit
- **Alcance:** línea 38.
- **Descripción:** la evidencia es "Este documento" y los "cierres firmados" no tienen responsable, formato ni criterio de aceptación.

### 10. Sopas de identificadores — Severidad: Nit
- **Alcance:** líneas 43, 51-52, 65, 76-79.
- **Descripción:** `bd`, `segurity`, `INV-01`/`R-I02`, `M-001`-`M-008`, `drift report` y `EGM.md` se usan sin glosa.

### 11. Métricas sin base — Severidad: Nit
- **Alcance:** línea 37.
- **Descripción:** "accuracy 0,96; F1 0,965; p50 1,19 ms" no indica tamaño de muestra, clases ni método; la "latencia de `/orientar` por etapa" presupone etapas no enumeradas.

### 12. Verificación imprecisa — Severidad: Nit
- **Alcance:** línea 124.
- **Descripción:** "268 passed, 1 warning" no identifica el warning, dato relevante si se defiende como evidencia.
