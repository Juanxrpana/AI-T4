# Goldfish Review Report — Zoom Out intermedio (Etapa 8)

**Objetivo:** `docs/08-auditoria-mantenimiento.md` (líneas 1-127)
**Revisor:** `egm-zoom-out`
**Contexto obligatorio:** `docs/09-plan-mantenimiento.md` y hallazgos de las etapas 5-7.

## Reviewer Status

| Reviewer | Estado |
| --- | --- |
| `egm-zoom-out` | completed |

## Hallazgos

### 1. Dos artefactos, no tres — Severidad: Blocker
- **Alcance:** §§3.3, 3.4, 4, 5 y 6 frente a `docs/09`.
- **Razonamiento:** asumida la duplicación, lo que queda no es texto redundante sino divergencia con dos ciclos de vida: `09` ya contiene M-009..M-012 con más detalle y columna de estado, mientras `08` conserva copias más pobres y, en §3.2, presenta como "ajuste necesario" trabajo que `09` ya ejecutó.
- **Decisión:** `08` = registro de auditoría (hallazgo, evidencia ejecutada, criterio de cierre, firma); `09` = plan vivo (registros, cronograma, indicadores, capacitación). Eliminar de `08` §3.3, §3.4 y §4 completas, y las columnas "acción de mantenimiento" y "capacitación" de §5; dejar un puntero a `09`. La evidencia pertenece a la fila de cada hallazgo; no crear una matriz aparte.

### 2. Contenido YAGNI en §§3.1 y 3.5 — Severidad: Major
- **Alcance:** líneas 45-53 y 90-95.
- **Razonamiento:** elogios del plan del compañero y erratas de un `.docx` que dejó de ser fuente de verdad no sostienen ninguna decisión. §3.2 debe reducirse a las brechas que `09` aún no cubre (anexo MIDI, simulacro de restauración); el resto es trabajo ya registrado.

### 3. La matriz de §5 sigue siendo un mapa de acciones — Severidad: Major
- **Alcance:** líneas 110-121.
- **Razonamiento:** aun completando H-11/H-15/H-16, la matriz no registra cierres: no tiene fecha, entorno, responsable ni evidencia verificable, y duplica el backlog de `09`.
- **Recomendación:** sustituirla por un bloque de cierre por hallazgo, con el código M-xxx de `09` como referencia.

### 4. Tres superficies de estado — Severidad: Major
- **Alcance:** §1 (líneas 10-18), columna `Estado` de §2 y estado de tareas en `09`.
- **Razonamiento:** sin taxonomía común, dividir el documento no corrige nada: el lector sigue sin saber si "Parcial", "En verificación", "Contrastado" o "Script listo" significan lo mismo. El registro de auditoría debe ser el único dueño del estado de hallazgos (`Abierto / En verificación / Cerrado con evidencia`); `09` solo del estado de ejecución de tareas.

### 5. El problema raíz sobrevive a la reestructuración — Severidad: Blocker
- **Alcance:** todo el documento.
- **Razonamiento:** el documento trata un déficit de verificación como déficit documental. Cada cierre es una afirmación de código ("Resuelto (código)", HMAC firmado) sin evidencia ejecutada en el entorno destino: no hay restauración real, ni CI, ni despliegue del secreto, ni comparación antes/después de `/orientar`. La seguridad se cierra endpoint por endpoint con un HMAC propio, dejando `/sesiones` y `/conocimiento` fuera: el problema raíz es la ausencia de una frontera de identidad única entre PHP y FastAPI, no la falta de nonce.
- **Recomendación:** ningún cambio documental resuelve esto por sí solo; el registro debe exigir evidencia ejecutada con fecha y entorno, o seguirá siendo un changelog.

### 6. §6 replica §1 — Severidad: Nit
- **Alcance:** líneas 122-127.
- **Razonamiento:** la verificación repite la tabla de estado. Conservarla solo como anexo de comandos y salidas fechadas; si no, eliminarla.
