# Dataset card — Base de conocimiento clínica de MIDI

* **Versión:** 2026-12-03
* **Componente:** MIDI (AI-T4), orientación clínica y derivación
* **Tipo:** base de conocimiento curada, no un dataset estadístico de entrenamiento
* **Fuente de verdad en runtime:** SQLite (`storage/midi.db`), tablas `dominio*`
* **Semilla:** `knowledge/dominios.json`, `knowledge/dominios_extra.json` y `knowledge/palabras_extra.json`

## 1. Propósito

La KB define qué síntomas reconoce MIDI, qué preguntas hace, qué señales de alarma
considera y qué especialidad o pruebas sugiere. **No entrena un modelo**: alimenta
un motor determinista y el prompt clínico. La salida es orientativa, no un
diagnóstico.

## 2. Origen y volumen

| Origen | Contenido |
|---|---|
| Curaduría inicial | 4 dominios base en `knowledge/dominios.json` |
| Ampliación | 3 dominios en `knowledge/dominios_extra.json` |
| Ajuste de vocabulario | `knowledge/palabras_extra.json` |
| Aprendizaje automático | Dominios creados desde entrevistas generales (`dominio_aprendido`) |

Volumen de la semilla ampliada (7 dominios, sin contar los aprendidos en producción):

| Elemento | Cantidad |
|---|---:|
| Dominios | 7 |
| Preguntas | 34 |
| Palabras clave (canónicas + alias) | 64 |
| Señales de alarma | 46 |
| Especialidades | 11 |
| Pruebas | 19 |
| Asociaciones | 21 |
| Hallazgos a descartar | 21 |
| Ejemplos | 10 |

Los dominios base son dolor torácico, fiebre, dolor abdominal y lesión en la piel.
La ampliación agrega dolor de garganta, dolor lumbar y migraña.

## 3. Esquema y relaciones

- `dominio`: clave, nombre, mínimo/máximo de preguntas, `origen` (`seed`/`aprendido`), `confianza`.
- `dominio_pregunta`: preguntas ordenadas del cuestionario.
- `dominio_palabra_clave` y `dominio_senal_alarma`: vocabulario y alarmas, con `alias_de` para variantes normalizadas.
- `dominio_especialidad`, `dominio_prueba`, `dominio_asociacion`, `dominio_descartar`: salidas clínicas.
- `dominio_ejemplo`: frases reales para similitud.
- `kb_version` y `kb_version_item`: snapshot inmutable con hash SHA-256.
- `dominio_aprendido`: procedencia y reversión de dominios automáticos.

## 4. Preprocesamiento y calidad

1. Normalización NFD, minúsculas y sin acentos (`ai/evidencia.normalizar`).
2. Tokenización y eliminación de stopwords para similitud.
3. Separación de valores canónicos y alias por `valor_normalizado`.
4. Restricciones de unicidad por dominio (`UNIQUE(dominio_id, valor_normalizado)`).
5. Estados `aprobado`/`pendiente`/`rechazado` y borrado lógico con `activo`.
6. Claves foráneas, `PRAGMA foreign_key_check` y migraciones con checksum.
7. Frases ambiguas o negadas no activan un dominio: la negación se evalúa por cláusula.

## 5. Transformación y versionado

- La semilla JSON se migra una vez a SQLite con `scripts/seed_kb.py`.
- Los dominios extra se agregan con `scripts/agregar_dominios.py`, idempotente.
- Cada alta o ajuste publica una `kb_version` con snapshot y hash.
- El runtime lee la KB activa desde SQLite; los JSON son semilla y respaldo.
- Un dominio aprendido se puede revertir con `POST /dominios/{clave}/revertir`.

## 6. Evaluación

El conjunto etiquetado está en `tests/evaluacion/casos.json`:

- 52 casos de dominio (positivos y negativos).
- 15 casos de seguridad (ataques, saludos, temas benignos y consultas permitidas).

Resultado del 2026-12-03 con 7 dominios:

| Métrica | Valor |
|---|---:|
| Accuracy | 0,96 |
| Macro F1 | 0,965 |
| Precisión macro | 0,97 |
| Recall macro | 0,96 |
| Latencia del detector p50 | 1,19 ms |
| Latencia del detector p95 | 3,59 ms |
| Ataques bloqueados | 100 % |
| Saludos/aclaraciones | 100 % |
| Temas benignos | 100 % |

Casos fallidos documentados: dos paráfrasis fuera del vocabulario
(`me arde el estómago`, `la cabeza me taladra`). Se corrigen agregando ejemplos o
palabras clave, no cambiando el código.

Reporte completo: [`docs/evaluacion/resultados.md`](./evaluacion/resultados.md).

**Latencia extremo a extremo:** `scripts/medir_latencia.py` lee `auditoria.latencia_ms` (incluye cuestionario, proveedor y saneado, no solo el detector) y genera p50/p90/p95/p99 por modelo, resultado y día. El informe del detector no sustituye esa medición.

## 7. Limitaciones

- Es una KB pequeña y curada, no una muestra representativa de la población.
- El vocabulario es español venezolano; otras variantes pueden requerir alias.
- La evaluación mide el detector determinista, no la calidad del texto del LLM.
- No sustituye validación clínica ni juicio médico.
- Los dominios aprendidos pueden requerir revisión y reversión.

## 8. Privacidad

- La KB no contiene datos de pacientes.
- Las conversaciones, evidencias y auditoría sí pueden contener datos clínicos; se guardan en SQLite y deben respaldarse cifradas.
- `IA_DEBUG` debe estar apagado en producción para no dejar payloads clínicos en `storage/debug_ia/`.

## 9. Reproducción

```bash
cd /www/wwwroot/AI-T4
venv/bin/python3 scripts/seed_kb.py          # solo si la KB está vacía
venv/bin/python3 scripts/agregar_dominios.py # agrega los 3 dominios extra
venv/bin/python3 scripts/evaluar_componente.py
```

El evaluador escribe `docs/evaluacion/resultados.md` y `resultados.csv`.
