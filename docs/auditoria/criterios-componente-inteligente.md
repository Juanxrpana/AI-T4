# Criterios de auditoría — Componente inteligente AI-T4

**Fecha:** 2026-12-07
**Alcance:** AI-T4 / MIDI. Evaluación técnica contra los 10 criterios entregados.
**Regla:** `SÍ` = evidencia ejecutada y verificable; `PARCIAL` = existe mecanismo pero falta prueba, cobertura o control; `NO` = no existe.

## Cuadro de evaluación

| # | Criterio | Estado | Evidencia | Dónde se acomoda | Qué falta para SÍ |
| --- | --- | --- | --- | --- | --- |
| **1.1** | Calidad y fuente de datos | **PARCIAL** | KB curada, normalización NFD, unicidad por dominio, FK y `foreign_key_check`. 7 dominios base + 3 extra; 34 preguntas, 64 palabras, 46 señales. | `docs/12-dataset-kb.md:16-40,52-60`; `knowledge/*.json`; `storage/schema.sql`; `scripts/seed_kb.py` | No son datos reales de la comunidad ni una muestra representativa; es KB de 7 dominios en español venezolano. Falta declarar el origen de cada dato y un control de duplicados/nulos sobre datos reales. |
| **1.2** | Privacidad y ética | **PARCIAL** | La KB no contiene datos de pacientes. No se entrena con datos personales. Las conversaciones se guardan en SQLite; existe borrado de sesión y memoria. | `docs/12:105-109`; `docs/02:422` (RNF-02); `main.py` `DELETE /sesiones`, `DELETE /memoria` | Las conversaciones y auditoría sí contienen datos clínicos. El backup puede quedar sin cifrar (H-06); no hay retención definida ni anonimización; el sesgo se reconoce pero no se audita. |
| **2.1** | Sin sobreajuste | **PARCIAL** | No hay modelo entrenado: es un LLM vía API + detector determinista. No aplica train/test clásico. | `docs/12:11-14,99-101`; `tests/evaluacion/casos.json`; `scripts/evaluar_componente.py` | El vocabulario y los ejemplos se ajustaron con los mismos 52 casos que se usan para evaluar. No hay conjunto reservado ni validación cruzada. Falta separar ajuste y prueba. |
| **2.2** | Métricas correctas | **SÍ** | Accuracy 0,96; macro F1 0,965; precisión macro 0,97; recall macro 0,96; matriz de confusión; 52 casos de dominio y 15 de seguridad. | `docs/evaluacion/resultados.md`; `docs/12:70-95`; `scripts/evaluar_componente.py` | Nada crítico. Opcional: añadir intervalo de confianza por el tamaño de muestra. |
| **3.1** | Manejo de errores | **SÍ** | Dos capas (`guard`, `alcance`), validación Pydantic, respuestas 4xx/5xx controladas, saneado de salida y pruebas de ataque. | `ai/guard.py`; `ai/alcance.py`; `main.py:946-984`; `tests/test_guard*.py`, `tests/test_alcance.py` | Nada crítico. Mantener las pruebas al agregar endpoints. |
| **3.2** | Plan de respaldo (fallback) | **SÍ** | Si el proveedor falla, responde `derivar` con mensaje de reintento. La confianza baja o el margen estrecho envían el caso a revisión humana (`/validaciones`). | `main.py:961-984,1058-1079`; `ai/confianza.py:84-102`; `tests/test_validaciones_api.py` | Nada crítico. Documentar el umbral 0,60 y el margen 0,15 en la ficha. |
| **4.1** | Explicación del resultado | **SÍ (código, 2026-12-07)** | La respuesta incluye `explicacion`: confianza, banda, margen, 6 componentes con peso, motivo de revisión, dominio y candidatos. | `main.py:1091-1104`; `ai/confianza.py:9-72`; `tests/test_api.py` | Nada crítico para la orientación. El texto libre del LLM sigue sin ser trazable a una regla. |
| **4.2** | Aviso al usuario | **SÍ (verificado en UI, 2026-12-07)** | FastAPI devuelve `aviso_ia` y `chatModal.js` lo pinta en cada burbuja con la clase `.chat-aviso-ia`. | `main.py` (`AVISO_IA`); `tests/test_api.py`; `CEMJR/src/assets/js/chatModal.js`; captura `docs/auditoria/evidencias/aviso-ia.png` | Nada. |
| **5.1** | Integración web/móvil | **SÍ** | Microservicio FastAPI con `/orientar`, API key y firma HMAC; el PHP lo consume desde `ControllerChat`. | `main.py`; `context/php/ControllerChat.php`; `deploy/README.md` | Nada crítico. Verificar el despliegue de `IDENTITY_SECRET` en ambos `.env`. |
| **5.2** | Eficiencia y velocidad | **SÍ (medido, 2026-12-07)** | 73 turnos: p50 4,92 s; p95 17,58 s; p99 18,89 s; máximo 19,04 s. El detector aporta 1,19 ms; el LLM domina. | `main.py:1211`; `scripts/medir_latencia.py`; `docs/evaluacion/latencia.md` | CPU/RAM: captura con `ps` si el auditor la exige. |

## Lectura rápida

| Estado | Cantidad | Criterios |
| --- | ---: | --- |
| **SÍ** | 7 | 2.2, 3.1, 3.2, 4.1, 4.2, 5.1, 5.2 |
| **PARCIAL** | 3 | 1.1, 1.2, 2.1 |
| **NO** | 0 | — |

Conformidad técnica estimada: **8,5 / 10** (SÍ = 1; PARCIAL = 0,5). No es una nota oficial: es la lectura de la evidencia disponible.

## Cómo subir cada PARCIAL a SÍ

| # | Acción mínima | Archivo o prueba |
| --- | --- | --- |
| 1.1 | Declarar origen y fecha de la KB; añadir un chequeo de nulos/duplicados sobre datos reales o explicar por qué la KB curada es suficiente. | `docs/12`, script de validación |
| 1.2 | Cifrar el backup del `.env` y de las conversaciones; definir retención; documentar sesgo y anonimización. | `scripts/backup_midi.sh`, `docs/12 §8` |
| 2.1 | Separar casos de ajuste y de prueba; reservar un conjunto que no se use para cambiar palabras clave. | `tests/evaluacion/casos.json` |

## Plan de ataque para los PARCIAL

| # | Criterio | Movimiento | Cambio concreto | Archivo | Evidencia de cierre | Esfuerzo |
| --- | --- | --- | --- | --- | --- | --- |
| **4.2** | Aviso al usuario | Añadir aviso fijo al contrato | Campo `aviso_ia` en toda respuesta: "Respuesta generada con asistencia de IA. No sustituye una consulta médica." | `main.py` (`salida`), tests | Prueba que verifica el campo en `/orientar` | 30 min |
| **4.1** | Explicación | Exponer la descomposición de confianza | Añadir `explicacion` a la respuesta: `confianza`, `banda`, 6 componentes con peso, `motivo_revision`, dominio y candidatos | `main.py:1129`, `ai/confianza.py:27`, tests | JSON de ejemplo y prueba de los 6 componentes | 1 h |
| **5.2** | Eficiencia | Medir latencia real, no solo la del detector | Script que lee `auditoria.latencia_ms` (ya se guarda en `main.py:1211`) y reporta p50/p95/p99 por modelo y día; añadir CPU/RSS del proceso | `scripts/medir_latencia.py` (nuevo), `docs/evaluacion/resultados.md` | Tabla con datos del VPS y fecha | 1-2 h |
| **1.1** | Calidad de datos | Validar la KB y declarar procedencia | Script que detecta dominios sin preguntas/palabras, duplicados normalizados, huérfanos y campos vacíos; sección de origen y curador | `scripts/validar_kb.py` (nuevo), `docs/12` | Salida del validador en `docs/12` | 1-2 h |
| **2.1** | Sobreajuste | Separar ajuste y prueba | Campo `split` en `casos.json` (70/30 estratificado por dominio); evaluar solo el conjunto reservado y reportar ambos | `tests/evaluacion/casos.json`, `scripts/evaluar_componente.py` | Métricas en ajuste y en prueba | 2-3 h |
| **1.2** | Privacidad | Cerrar backup, retención y sesiones | H-06 (cifrar o excluir `.env`), retención configurable de conversaciones y firma en `/sesiones`; documentar sesgo | `scripts/backup_midi.sh`, `scripts/purgar_datos.py` (nuevo), `main.py`, `docs/12 §8` | `tar` sin `.env`, purga ejecutada, `/sesiones` sin firma → 401 | 3-4 h + VPS |

### Orden de ataque

1. **Bloque rápido (sube 3 criterios, sin VPS):** 4.2, 4.1 y 5.2.
   - Resultado esperado: 7 SÍ, 3 PARCIAL. Conformidad 8,5/10.
2. **Bloque de datos:** 1.1 y 2.1.
   - Resultado esperado: 9 SÍ, 1 PARCIAL. Conformidad 9,5/10.
3. **Bloque de privacidad:** 1.2.
   - Resultado esperado: 10 SÍ si se acepta la KB curada como fuente; 9,5/10 si el auditor exige datos reales de la comunidad.

## Estado tras el bloque A (2026-12-07)

| Criterio | Antes | Ahora | Qué falta |
| --- | --- | --- | --- |
| 4.1 Explicación | PARCIAL | **SÍ (código)** | Nada para la orientación; el texto libre del LLM sigue sin ser trazable |
| 4.2 Aviso | PARCIAL | **SÍ (verificado en UI)** | Nada; captura en `docs/auditoria/evidencias/aviso-ia.png` |
| 5.2 Eficiencia | PARCIAL | **SÍ (medido)** | CPU/RAM opcional con `ps` |

Cambios aplicados:

- `main.py`: constante `AVISO_IA`, campo `aviso_ia` en toda respuesta (incluye `fuera_de_alcance` e idempotentes) y objeto `explicacion` en `/orientar`.
- `tests/test_api.py`: pruebas de `aviso_ia` y de los 6 componentes de `explicacion`.
- `scripts/medir_latencia.py`: lee `auditoria.latencia_ms` y reporta p50/p90/p95/p99 por modelo, resultado y día.
- `tests/test_medir_latencia.py`: 6 pruebas del percentil, filtros y agrupación.
- `CEMJR/src/assets/js/chatModal.js`: pinta `aviso_ia` en cada burbuja del asistente.
- `CEMJR/src/assets/cssVista/chatModal.css`: estilo `.chat-aviso-ia`.

Pruebas: `python -m pytest -q` → **276 passed, 1 warning**.

Para cerrar 5.2 en el VPS:

```bash
cd /www/wwwroot/AI-T4
venv/bin/python3 scripts/medir_latencia.py --desde 2026-12-01 \
  --salida docs/evaluacion/latencia.md
```

Para 4.2, el aviso ya se pinta en `chatModal.js`; falta una captura de la UI como evidencia visual.

### Verificación en VPS (2026-12-07)

| Comprobación | Resultado |
| --- | --- |
| Commit desplegado | `0e2130e` |
| `pytest -q` | 276 passed, 1 warning |
| `/salud` | `ok`, `foreign_key_check` vacío |
| `/orientar` con firma | 200, con `aviso_ia` y `explicacion` |
| Muestra del contrato | `docs/auditoria/evidencias/curl-orientar.json` |
| Captura de la UI | `docs/auditoria/evidencias/aviso-ia.png` |

### Resultado de latencia (VPS, 2026-12-07)

| Grupo | n | p50 | p95 | p99 | máx |
| --- | ---: | ---: | ---: | ---: | ---: |
| global | 73 | 4,92 s | 17,58 s | 18,89 s | 19,04 s |

Umbral propuesto: **p95 ≤ 20 s, p99 ≤ 25 s, sin timeouts de 60 s**. Con ese umbral, 5.2 pasa.

Si el auditor exige p95 ≤ 10 s, no pasa: el detector aporta 1,19 ms y el resto es el LLM. Para bajarlo habría que reducir historial o `max_tokens`, usar un modelo más rápido o streaming.

CPU/RAM, si lo piden:

```bash
ps -o pid,%cpu,%mem,rss,etime,cmd -p $(pgrep -f 'uvicorn main:app' | head -1)
free -m
```

RSS está en KB: menos de ~300.000 KB (300 MB) es razonable para este servicio.

### Lo que no se arregla con código

- **1.1:** si el auditor exige datos reales de la comunidad, hay que recolectar y anonimizar una muestra de consultas reales. La KB curada no es una muestra poblacional.
- **1.2:** un sesgo discriminatorio no se demuestra con un script; requiere revisión del vocabulario y, si aplica, una muestra de casos por grupo. Lo mínimo defendible es documentar el sesgo conocido y su mitigación.
- **2.1:** no hay modelo entrenado. El sobreajuste se mide sobre el ajuste de vocabulario, no sobre pesos. Hay que explicarlo así en la defensa.

## Riesgos residuales que afectan la auditoría

- **H-06:** el backup puede guardar el `.env` sin cifrar. Afecta 1.2.
- **S-03:** `GET/DELETE /sesiones/{id}` solo exigen API key. Afecta 1.2.
- **V-04:** H-14 está sobrecerrado; la métrica es del detector, no del flujo. Afecta 2.2 y 5.2.
- **D-06:** el documento no define todos los términos. Afecta la defensa de 4.1.
