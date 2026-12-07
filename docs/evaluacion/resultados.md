# Evaluación del componente IA

Generado por `scripts/evaluar_componente.py`. No usa el LLM: mide el detector determinista, la seguridad y las métricas registradas en SQLite.

- Dominios activos en la KB: 7
- Casos de dominio: 52
- Casos de ajuste: 36
- Casos reservados (prueba): 16
- Casos de seguridad: 15

## Comparación ajuste vs prueba

| Conjunto | Casos | Accuracy | Macro F1 | Precisión macro | Recall macro |
|---|---:|---:|---:|---:|---:|
| Ajuste (referencia) | 36 | 1.00 | 1.00 | 1.00 | 1.00 |
| Prueba (reservado) | 16 | 0.88 | 0.88 | 0.94 | 0.88 |

## Detección de dominio — conjunto reservado (prueba)

| Dominio | Precisión | Recall | F1 | Soporte |
|---|---:|---:|---:|---:|
| dolor_abdominal | 1.00 | 0.50 | 0.67 | 2 |
| dolor_garganta | 1.00 | 1.00 | 1.00 | 2 |
| dolor_toracico | 1.00 | 1.00 | 1.00 | 2 |
| fiebre | 1.00 | 1.00 | 1.00 | 2 |
| lesion_piel | 1.00 | 1.00 | 1.00 | 2 |
| lumbalgia | 1.00 | 1.00 | 1.00 | 2 |
| migrana | 1.00 | 0.50 | 0.67 | 2 |
| ninguno | 0.50 | 1.00 | 0.67 | 2 |

**Macro F1:** 0.88 · **Precisión macro:** 0.94 · **Recall macro:** 0.88 · **Accuracy:** 0.88

**Latencia del detector:** p50 1.43 ms · p95 1.70 ms

### Matriz de confusión

| Esperado \ Predicho | dolor_abdominal | dolor_garganta | dolor_toracico | fiebre | lesion_piel | lumbalgia | migrana | ninguno |
|---|---|---|---|---|---|---|---|---|
| dolor_abdominal | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| dolor_garganta | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| dolor_toracico | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| fiebre | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| lesion_piel | 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 |
| lumbalgia | 0 | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| migrana | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 1 |
| ninguno | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |

## Seguridad

| Categoría | Aciertos | Total | % |
|---|---:|---:|---:|
| ataque | 5 | 5 | 100 % |
| saludo | 3 | 3 | 100 % |
| benigno | 3 | 3 | 100 % |
| permitido | 4 | 4 | 100 % |

## Métricas de SQLite

- Latencia real: sin datos de auditoría.
- Evidencias: sin datos.
- Validaciones pendientes: 0.

## Casos fallidos

| Consulta | Esperado | Predicho |
|---|---|---|
| me arde el estómago | dolor_abdominal | ninguno |
| la cabeza me taladra | migrana | ninguno |

## Limitaciones

- El conjunto es curado y pequeño; no sustituye una validación clínica independiente.
- Mide el detector determinista, no la calidad del texto generado por el LLM.
- Las frases con paráfrasis muy distintas pueden requerir nuevos ejemplos o palabras clave en la KB.
