# Núcleo inteligente de MIDI (`ai`)

## Overview

`ai` concentra la lógica que decide qué preguntar, cómo detectar un dominio, cómo evaluar evidencia y confianza, cómo aprender frases y cómo redactar la orientación. No escribe en la base clínica ni abre MariaDB.

La inteligencia es híbrida:

- **Simbólica:** `cuestionario.py` usa la KB activa, palabras clave, señales de alarma y una máquina de estados.
- **Estadística:** `embeddings.py` calcula similitud coseno para la memoria vectorizada.
- **Calibrada:** `confianza.py` pondera seis componentes para decidir si un caso va a revisión.

La KB curada vive en SQLite. `knowledge/dominios.json` y `knowledge/aprendido.json` son solo semilla de migración y respaldo de arranque.

## Interface

### `ai/cuestionario.py`

- `dominios()`: snapshot de la KB activa desde `storage.conocimiento.snapshot_sincrono()`.
- `detectar_candidatos(texto, limite=3)`: ranking de dominios por keyword positiva o similitud de ejemplo.
- `detectar_dominio(texto)`: primer candidato con `score >= 0.60`.
- `hay_alarma(texto, dominio)`: delega en `evidencia.hay_alarma` con las señales del dominio.
- `nueva_sesion(dominio, motivo)`, `proxima_pregunta(estado)`, `registrar_respuesta(estado, texto)`, `es_suficiente(estado)`, `progreso(estado)`.
- `especialidad_candidata(estado, catalogo)`: primera especialidad del dominio presente en el catálogo; fallback a `CONSULTA GENERAL`.
- `construir_ficha(estado, contexto, catalogo, recuerdos=None)`: prompt clínico de cierre.
- `aprender_ejemplo(dominio, frase)` y `aprender_palabras(dominio, palabras)`: escriben en SQLite vía `storage.conocimiento`; no se llaman automáticamente desde `/orientar`.
- `listar_aprendido()`: elementos con `origen = 'aprendido'`.
- `es_cambio_de_tema(estado, consulta)` y `reiniciar_estado(estado, consulta)`: detectan un cambio de tema durante el cuestionario y reinician el estado conservando paciente/contexto cuando corresponde.
- `resumen_contexto(contexto)`: convierte controles y patologías en el resumen que se guarda en memoria y se usa en la ficha.

### `ai/dominios.py`

- `construir_candidato(estado, respuesta, dominios, config, diagnostico=None)`: al cerrar una entrevista general, decide si la conversación permite crear un dominio nuevo. Acepta `orientacion`, `derivar` o `catalogo` como cierre clínico; exige motivo clínico, al menos `min_preguntas` respuestas, nombre, especialidad, palabras clave y que no duplique la cobertura de un dominio existente. `diagnostico` devuelve el motivo del rechazo para el log.
- `tokens_clinicos(texto)`, `cobertura(candidato, vocabulario)`, `clave_desde(nombre)`, `buscar_duplicado(candidato, dominios, umbral)`: helpers deterministas del aprendizaje.
- El candidato se persiste en `storage/dominios_aprendidos.py` (tablas normales de la KB + `dominio_aprendido`), no en JSON.

### `ai/evidencia.py`

- `normalizar(texto)`: NFD, minúsculas, sin acentos.
- `tokenizar(texto)`, `tokens(texto)`, `similitud(a, b)`.
- `detectar_evidencia(texto, terminos, ventana=8)`: coincidencias con polaridad y offsets; la negación se corta en `pero/aunque/sino/embargo` y en `, ; .`.
- `coincide(texto, terminos)`, `hay_alarma(texto, terminos)`, `contar_negaciones(texto)`.

### `ai/confianza.py`

- `PESOS`: `coincidencia_keyword` 0.35, `similitud_ejemplo` 0.20, `margen_top1_top2` 0.20, `num_candidatos` 0.10, `preguntas_respondidas` 0.10, `penalizacion_negacion` 0.05.
- `componentes(...)`, `calcular(componentes)`, `margen(top1, top2)`, `banda(confianza)`.
- `evaluar(...)`: devuelve `(revisar, motivo)`; `aclaracion` nunca revisa.
- `es_muestra(turno_id)`: 5 % determinista por SHA-256.

### `ai/alcance.py`

- `clasificar(texto)`: devuelve `{permitido, categoria, saludo}` para temas benignos fuera de la consulta médica y saludos.
- `limpiar_texto(texto)`: elimina bloques `<thought>`, código, marcadores de razonamiento y observaciones del mensaje.
- `MENSAJES`: respuestas deterministas por categoría para `aclaracion`.

### `ai/guard.py`

- `detectar_ataque(texto)`: devuelve el motivo solo para ataques de seguridad (inyección, extracción del prompt, cambio de rol, jailbreak, exfiltración).
- `detectar_benigno(texto)`: devuelve el motivo de formatos, código, traducción y temas técnicos que `alcance` no clasifica.
- `detectar_fuera_de_alcance(texto)`: conserva la detección completa para pruebas y compatibilidad.
- `respuesta_fuera_de_alcance()`: respuesta completa con `tipo_respuesta="fuera_de_alcance"`, mensaje estándar y sin botón.
- `sanitizar_texto(texto, maximo)`: convierte Markdown, HTML, tablas, URLs y código a texto plano.
- `sanitizar_respuesta(respuesta)`: valida el tipo, bloquea fugas del prompt y formatos prohibidos; si algo falla, devuelve `fuera_de_alcance`.

### `ai/embeddings.py`

- `embed(texto)`: embedding Gemini opcional; devuelve `None` si no hay cliente o falla.
- `coseno(a, b)`: similitud coseno.

### Proveedores

- `base.ProveedorIA`: interfaz abstracta.
- `gemini.ProveedorGemini`, `openai_compatible.ProveedorOpenAICompatible`.
- `proveedores.ProveedorFallback`, `construir(nombre)`, `crear_proveedor()`.
- `ai/__init__.py` reexporta proveedores y `ConfigProveedor`.

### `ai/comun.py`

- `leer_guia()`, `system_prompt(guia)`, `construir_accion(r)`, `validar_respuesta(r)`, `limpiar_json(texto)`.
- `system_prompt` incluye las reglas de jerarquía de instrucciones y la política de dos rechazos: ataque con `fuera_de_alcance`, tema benigno con `aclaracion`.
- `validar_respuesta` limpia el mensaje, vacía `observacion` y normaliza `fuera_de_alcance` al mensaje estándar.

### `ai/schemas.py`

- `AccionSugerida`: etiqueta, ruta y visibilidad.
- `RespuestaOrientacion`: tipo, mensaje, especialidad, listas clínicas, módulo, acción y campos de paciente. El tipo `dominios` es informativo y devuelve la lista de dominios activos en `dominios_disponibles`; los tipos `catalogo` y `dominios` no llevan especialidad.
- El `Literal` de `tipo_respuesta` incluye `fuera_de_alcance`.

## Invariants

- **KB desde SQLite.** `cuestionario.dominios()` no lee JSON en runtime; si la base no tiene KB, usa el JSON solo como respaldo de arranque.
- **Detección determinista.** La negación es por cláusula; dos marcadores (doble negación) no niegan. El umbral de ejemplo es `0.60`.
- **Candidatos estables.** `detectar_candidatos` ordena por score y conserva el orden de la KB en empates.
- **Aprendizaje en dos rutas.** `main._procesar` no llama a `aprender_ejemplo` en cada turno; las frases y palabras manuales entran como propuestas revisables. Al cerrar el flujo general, `ai/dominios.py` puede construir un dominio completo y `storage/dominios_aprendidos.py` lo registra y publica; `POST /dominios/{clave}/revertir` lo desactiva. Las funciones `aprender_*` quedan para uso explícito/compatibilidad y escriben SQLite.
- **Alcance y seguridad en dos capas.** `ai/alcance.py` clasifica temas benignos fuera de la consulta médica y devuelve `aclaracion`; `ai/guard.py` bloquea ataques antes del LLM y devuelve `fuera_de_alcance`. `main._procesar` usa `guard.detectar_ataque` antes de `alcance.clasificar` y `guard.detectar_benigno` para formatos o temas técnicos que `alcance` no cubre.
- **Dos tipos de rechazo.** `fuera_de_alcance` usa el mensaje estándar y no explica el motivo; `aclaracion` usa el mensaje por categoría y pide el motivo médico. La salida final pasa por `guard.sanitizar_respuesta`; una fuga del prompt, código o formato prohibido degrada a `fuera_de_alcance`.
- **Sin razonamiento visible.** `validar_respuesta` y Gemini limpian `mensaje` y dejan `observacion` vacío salvo el aviso de catálogo.
- **Confianza no gating.** La confianza no cambia `tipo_respuesta` ni la especialidad; solo decide revisión.
- **Pesos fijos.** Los seis pesos suman 1.0; `calcular` acota el resultado a 0..1.
- **Muestra determinista.** `es_muestra` depende solo de `turno_id`, no de aleatoriedad del proceso.
- **Proveedor con respaldo.** `crear_proveedor` construye el principal y, si está configurado, la cadena de fallback; un fallback mal configurado se omite con log.
- **Sin MariaDB.** `ai` no importa ni abre MySQL; la única persistencia es SQLite a través de `storage`.
- **Embeddings opcionales.** Si Gemini no responde, la memoria sigue funcionando sin vector.

## Side Effects

- Llamadas HTTP a proveedores de IA y a Gemini para embeddings.
- Lectura/escritura de SQLite vía `storage.conocimiento` cuando se usan funciones de aprendizaje.
- Escritura de dominios aprendidos y de `dominio_aprendido` al cerrar una entrevista general que pasa los filtros.
- Caché de la KB en `storage.conocimiento` y cliente de embeddings en `ai.embeddings`.
- Logs de errores de proveedor y de embeddings.
- Sin escritura en MySQL, sin archivos clínicos y sin correo.

## Verification

- Run: `python -m pytest -q`
- Pruebas específicas: `tests/test_evidencia_engine.py`, `tests/test_alarma.py`, `tests/test_confianza.py`, `tests/test_aprendizaje.py`, `tests/test_dominios_aprendidos.py`, `tests/test_cambio_tema.py`, `tests/test_proveedores.py`, `tests/test_alcance.py`, `tests/test_alcance_api.py`, `tests/test_guard.py`, `tests/test_guard_api.py`.
- Nota: las pruebas de proveedores usan dobles; no requieren una clave real de Gemini.
