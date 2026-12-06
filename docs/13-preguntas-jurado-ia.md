# Preguntas del jurado — componente IA (Electiva IV)

Guía de respuestas breves para el interrogatorio. Cada bloque corresponde a un
ítem del baremo.

## 1.1 Capacidad de respuesta

**¿Qué hace exactamente el componente?**
Recibe una consulta en lenguaje natural, detecta si corresponde a un dominio
clínico, hace preguntas guiadas, recupera antecedentes si hay cédula y devuelve
una orientación: especialidad, asociaciones, hallazgos a descartar, pruebas
sugeridas y señales de alarma. No diagnostica ni receta.

**¿Qué casos cubre?**
Siete dominios base (dolor torácico, fiebre, dolor abdominal, lesión en la piel,
dolor de garganta, dolor lumbar y migraña), más dominios aprendidos. Fuera de eso
responde catálogo, navegación, datos del paciente, registro de paciente,
emergencia o rechazo de alcance.

**¿Qué pasa si no entiende la consulta?**
Pide una aclaración con una pregunta concreta. Si el caso es vago, no inventa un
dominio. Si detecta una señal de alarma, responde `emergencia` sin más preguntas.

**¿Cómo evitan respuestas peligrosas?**
El prompt prohíbe diagnósticos y recetas; `ai/guard.py` sanea la salida y bloquea
fugas del prompt o código; `ai/alcance.py` rechaza temas fuera de la consulta
médica. La validación es orientativa y el médico decide.

## 1.2 Razonamiento e inferencia

**¿Cómo infiere el dominio?**
`ai/cuestionario.py` compara la frase con palabras clave canónicas, alias y
ejemplos; la negación se evalúa por cláusula. Si hay coincidencia, inicia el
cuestionario determinista del dominio. Si no, usa el flujo general con el LLM.

**¿Por qué mezclan reglas y LLM?**
Las reglas dan reproducibilidad, control de preguntas y trazabilidad. El LLM
aporta comprensión del lenguaje y redacción de la orientación final. Ninguno de
los dos decide solo: la máquina de estados decide el flujo y el LLM redacta.

**¿Cómo calculan la confianza?**
`ai/confianza.py` combina seis componentes con pesos fijos: coincidencia de
keyword 0,35; similitud de ejemplo 0,20; margen top1-top2 0,20; número de
candidatos 0,10; preguntas respondidas 0,10; penalización por negación 0,05.
La confianza decide revisión, no el tipo de respuesta.

**¿Qué evidencia queda?**
`evidencia_turno` guarda la ficha resumida, hashes, versión de KB, modelo,
componentes, candidatos y confianza. `validacion` permite revisión humana
posterior.

## 1.3 Aprendizaje y actualización

**¿El sistema aprende?**
Sí, en dos rutas. La manual crea propuestas revisables de palabras, ejemplos o
preguntas. La automática, al cerrar una entrevista general, puede crear un
dominio completo con `ai/dominios.py` y `storage/dominios_aprendidos.py`.

**¿Cómo evitan que aprenda basura?**
Exige motivo clínico, al menos 3 preguntas (reales o propuestas por el modelo),
nombre válido, especialidad médica, palabras clave y que no duplique la cobertura
de un dominio existente (umbral 0,65). Todo queda auditado en `dominio_aprendido`.

**¿Se puede revertir?**
Sí: `POST /dominios/{clave}/revertir` desactiva el dominio, marca la auditoría y
publica una nueva `kb_version` sin borrar conocimiento.

**¿Cómo se actualiza la KB?**
La semilla vive en JSON; `scripts/seed_kb.py` la migra una vez y
`scripts/agregar_dominios.py` agrega dominios extra de forma idempotente. Cada
cambio publica una versión con hash.

## 2.1 Métricas de evaluación

**¿Qué métricas tienen?**
Detección de dominio: precisión, recall, F1 macro, accuracy y matriz de
confusión. Seguridad: ataques bloqueados, saludos, temas benignos y consultas
permitidas. Latencia del detector y latencia real de los turnos. Confianza
promedio y revisiones.

**¿Cuál es el resultado?**
Con 52 casos de dominio y 15 de seguridad: accuracy 0,96, macro F1 0,965,
precisión macro 0,97, recall macro 0,96. Seguridad 100 % en las cuatro
categorías. Latencia del detector p50 ≈1,2 ms.

**¿Por qué no hay una matriz de confusión “de modelo”?**
Porque no entrenamos un clasificador supervisado. Evaluamos el detector
determinista con etiquetas por dominio, que es lo que decide el flujo. La matriz
de confusión está en `docs/evaluacion/resultados.md`.

**¿No es un conjunto muy pequeño o hecho a la medida?**
Sí, es un conjunto curado de 52 casos; no es una validación clínica
independiente. Por eso reportamos los fallos y las limitaciones. La métrica sirve
para comparar versiones y detectar regresiones, no para afirmar precisión
poblacional.

## 2.2 Pruebas, fallos y trazabilidad

**¿Cuántas pruebas tienen?**
La suite completa supera las 268 pruebas (`pytest -q`). Cubren detección,
negación, alarma, confianza, guard/alcance, JSON inválido, proveedor caído,
registro, aprendizaje y rutas.

**¿Prueban fallos o solo el camino feliz?**
Hay pruebas de ataques, temas benignos, respuestas vacías (`{}`), JSON inválido,
proveedor con excepción, duplicados, idempotencia y migraciones sobre una base
temporal.

**¿Cómo se audita?**
Cada turno escribe `auditoria_outbox`; el relay lo mueve a `auditoria` con
`INSERT OR IGNORE`. `auditoria_respuesta` desglosa la respuesta. `evidencia_turno`
y `validacion` permiten revisar y corregir.

**¿Cómo se articula con mantenimiento?**
`docs/08` tiene los hallazgos H-01 a H-12 y `docs/09` los registros M-001 a
M-012, incluidos los del componente IA: seguridad, evidencia, backups,
aprendizaje y documentación.

## 3.1 Técnica y justificación

**¿Por qué un LLM y no un clasificador propio?**
Porque el volumen de datos etiquetados es pequeño, el lenguaje del paciente es
variable y se necesita explicar la orientación. El clasificador determinista se
reserva para el dominio y las preguntas; el LLM para comprensión y redacción.

**¿Por qué no solo reglas?**
Las reglas solas no cubren paráfrasis, sinónimos ni redacción. El híbrido mantiene
control sin perder lenguaje natural.

**¿Qué hiperparámetros usan?**
Temperatura 0,3; `max_tokens` 2000; umbral de ejemplo 0,60; umbral de duplicado
0,65; pesos de confianza fijos; muestra dorada del 5 % por `turno_id`.

**¿Qué alternativas descartaron?**
Un modelo local (recursos y mantenimiento), un clasificador supervisado (falta de
datos etiquetados) y reglas puras (rigidez). El proveedor actual es OpenCode; el
fallback es opcional.

## 3.2 Datos y preprocesamiento

**¿De dónde salen los datos?**
De curaduría clínica del centro, semilla JSON y dominios aprendidos. No se usan
datos de pacientes para entrenar.

**¿Cómo limpian el texto?**
Normalización NFD, minúsculas, sin acentos, tokenización, stopwords, alias por
`valor_normalizado` y negación por cláusula.

**¿Cómo controlan la calidad?**
Unicidad por dominio, estados de aprobación, claves foráneas, `foreign_key_check`,
migraciones con checksum y snapshot de KB con hash.

**¿Hay sesgo?**
Sí: es una KB pequeña, en español venezolano y de un solo centro. Se mitiga con
alias, ejemplos y revisión, pero no es representativa de toda la población.

## 4.1 Componentes y requisitos

**¿Cuáles son los componentes?**
Proxy PHP, API FastAPI, motor de cuestionario, detector de dominio, capa de
seguridad, evidencia/confianza, SQLite, cliente PHP de solo lectura y frontend de
chat.

**¿Qué rol cumple la IA?**
Orientación y triaje: detectar dominio, preguntar, resumir y sugerir. No crea
pacientes, no agenda citas, no factura y no escribe en MySQL.

**¿Qué requisitos no funcionales cubre?**
Idempotencia por `peticion_id`, auditoría append-only, validación opcional,
límites de flujo, fallback de proveedor y separación de datos clínicos.

## 4.2 Arquitectura, pipeline y APIs

**¿Cómo es el pipeline?**
`POST /orientar` → sesión → consulta/turno → detección de dominio → preguntas →
evidencia/confianza → orientación → unidad de trabajo → auditoría/outbox.

**¿Qué contrato usan?**
`RespuestaOrientacion` en `ai/schemas.py`, serializado como JSON. Incluye tipo,
mensaje, especialidad, listas clínicas, progreso, acción sugerida, borrador de
paciente y dominios disponibles.

**¿Cómo se integra con PHP?**
`ControllerChat` envía `consulta`, `session_id` y `peticion_id` con headers de
usuario. `ControllerApi` expone GET de solo lectura para catálogo, doctores,
pacientes y controles.

**¿Por qué SQLite y no MySQL?**
El componente no debe escribir en la base clínica. SQLite guarda KB, sesiones,
evidencia y auditoría; MySQL sigue siendo la fuente clínica del sistema PHP.

## 5.1 Demostración en vivo

**¿Qué se puede mostrar?**
Dolor de pecho con preguntas y orientación, emergencia, catálogo, lista de
dominios, rechazo de ataque, registro de paciente y un dominio aprendido.

**¿Qué pasa si el proveedor falla?**
OpenCode es el proveedor actual. Si se configura fallback, se prueba el siguiente
modelo/proveedor; si no hay fallback o todos fallan, se devuelve una respuesta de
derivación y se registra el error. La demo debe tener capturas de respaldo.

**¿Se usan embeddings?**
No en la ficha. C-07 es opcional: Gemini calcula embeddings en segundo plano y
`/memoria/similares` los expone, pero la orientación usa memoria exacta por
usuario/paciente. El LLM actual es OpenCode; Gemini no redacta la orientación.

**¿Qué pasa si la respuesta del modelo viene vacía?**
Se detecta `{}`, se reintenta con una instrucción correctiva y, si persiste, se
prueba el siguiente modelo. Queda diagnóstico en el log.

## 5.2 Límites, ética y seguridad

**¿El sistema diagnostica?**
No. Orienta y sugiere una especialidad; el diagnóstico y el tratamiento los
define el médico.

**¿Cómo evitan alucinaciones?**
Prompt cerrado, catálogo real, reglas de alcance, saneado de salida, evidencia y
revisión humana. El LLM no decide el flujo ni la especialidad fuera del catálogo.

**¿Cómo protegen los datos?**
La KB no tiene datos de pacientes. Las conversaciones quedan en SQLite; los
backups deben cifrarse. `IA_DEBUG` se apaga en producción.

**¿Qué mejorarían?**
Validación clínica independiente, más dominios y ejemplos, CI con pruebas,
métricas de usuario real y reentrenamiento/ajuste con revisión médica.

## Cierre

**Idea fuerza:** MIDI es un componente de orientación clínica con un núcleo
determinista, un LLM acotado y trazabilidad completa. La IA no reemplaza al
médico: reduce el tiempo de triaje y ordena la información para que el médico
decida.
