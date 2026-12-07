---
title: "Arquitectura del componente inteligente MIDI"
subtitle: "Sistema CEM Jehová Rafa · Vista de componentes y flujo inteligente"
version: "1.1"
date: "2026-12-03"
---

# 2. Arquitectura del componente inteligente

## 2.1 Ficha del diagrama

| Elemento | Detalle |
|---|---|
| **Nombre** | Arquitectura del componente inteligente MIDI |
| **Tipo** | Diagrama de arquitectura por capas + vista de componentes del núcleo inteligente |
| **Propósito** | Evidenciar dónde reside la inteligencia, cómo se coordinan sus componentes y cómo se integra con el sistema PHP y los proveedores de IA |
| **Alcance** | Servicio FastAPI MIDI, base de conocimiento, memoria, proveedores de IA y sistemas externos |
| **Nivel** | Arquitectura lógica / componentes |
| **Fuente** | `main.py`, `ai/`, `tools/`, `storage/`, `knowledge/`, `config/` |

## 2.2 Vista 1: arquitectura por capas

> **Lectura del diagrama:** se organiza en tres columnas. La izquierda muestra el acceso y la exposición; el centro, el núcleo inteligente; la derecha, la integración y los sistemas externos. Las etiquetas son cortas para favorecer la lectura en diapositiva; el detalle de archivos y funciones está en la tabla 2.4.

```mermaid
flowchart LR
    subgraph LEFT["1-2 · ACCESO Y EXPOSICIÓN"]
        direction TB
        UI["Navegador<br/>chat"]
        PROXY["ControllerChat<br/>proxy PHP"]
        EP["POST /orientar"]
        AUTH["API key"]
        IDENT["Identidad<br/>por headers"]
        AUX["API de soporte"]
        UI -->|"consulta"| PROXY
        PROXY -->|"POST + headers"| EP
        EP --> AUTH
        EP --> IDENT
        EP --> AUX
    end

    subgraph CORE["3 · NÚCLEO INTELIGENTE MIDI"]
        direction TB
        ORQ["C-01<br/>Orquestador"]
        NLU["C-02<br/>NLU simbólica"]
        DM["C-03<br/>Motor de<br/>inferencia"]
        ALR["C-04<br/>Motor de<br/>alarmas"]
        LLM["C-08<br/>Capa generativa<br/>LLM"]
        GRD["C-09<br/>Guardrails"]
        KB[("C-05<br/>KB curada")]
        MEM[("C-06<br/>Memoria<br/>SQLite")]
        AUD["C-12<br/>Auditoría"]
        APRE["C-13<br/>Aprendizaje<br/>de dominios"]
        ORQ --> NLU
        ORQ --> DM
        ORQ --> ALR
        ORQ --> LLM
        ORQ --> APRE
        NLU --> KB
        DM --> KB
        ALR --> KB
        APRE --> KB
        APRE --> MEM
        ORQ --> MEM
        LLM --> GRD
    end

    subgraph RIGHT["4-5 · INTEGRACIÓN Y EXTERNOS"]
        direction TB
        CLI["C-10<br/>php_client<br/>GET"]
        CACHE["Caché catálogo<br/>600 s"]
        TOOLS["C-11<br/>Tools solo<br/>lectura"]
        PHP["CEMJR PHP"]
        DB[("MariaDB")]
        IA["OpenCode<br/>(LLM actual)"]
        CLI --> CACHE
        TOOLS --> CLI
        CLI --> PHP
        PHP --> DB
    end

    EP --> ORQ
    ORQ --> CLI
    LLM --> IA
    GRD --> EP
    EP --> MEM
    EP --> AUD
    EP --> PROXY

    classDef channel fill:#f8fafc,color:#0f172a,stroke:#64748b,stroke-width:1.5px
    classDef api fill:#f0f9ff,color:#0c4a6e,stroke:#0369a1,stroke-width:1.5px
    classDef core fill:#eef2ff,color:#1e1b4b,stroke:#4338ca,stroke-width:2px
    classDef data fill:#ecfdf5,color:#064e3b,stroke:#047857,stroke-width:1.5px
    classDef ext fill:#fff7ed,color:#7c2d12,stroke:#ea580c,stroke-width:1.5px

    class UI,PROXY,CLI,CACHE,TOOLS channel
    class EP,AUTH,IDENT,AUX api
    class ORQ,NLU,DM,ALR,LLM,GRD,APRE core
    class KB,MEM,AUD data
    class PHP,DB,IA ext
```

> **Estado actual:** el LLM es **OpenCode** (`deepseek-v4.1-flash`). C-07 (embeddings con Gemini) no se dibuja porque no se consume en el flujo clínico; el detalle queda en la tabla 2.4.

## 2.3 Vista 2: componentes del núcleo inteligente

> **Lectura del diagrama:** esta vista aísla el núcleo. Se distinguen cuatro formas principales de inteligencia —**simbólica**, **determinista**, **estadística** y **generativa**— más dos capas transversales: **control** (guardrails) y **aprendizaje** (C-13). Los guardrails controlan la salida antes de llegar al usuario.

```mermaid
flowchart LR
    IN["Consulta + contexto<br/>usuario · sesión · historial"] --> ORQ["C-01<br/>Orquestador"]
    ORQ --> NLU["C-02<br/>NLU simbólica"]
    NLU -->|"dominio detectado"| DM["C-03<br/>Motor de inferencia"]
    DM -->|"siguiente pregunta"| Q["Pregunta al usuario<br/>tipo aclaracion"]
    DM -->|"información suficiente"| FICHA["Constructor de ficha<br/>construir_ficha"]
    ORQ --> ALR["C-04<br/>Motor de alarmas"]
    ALR -->|"alarma"| EMG["Respuesta de emergencia"]
    CTX["Contexto clínico<br/>controles + patologías"] --> FICHA
    KB[("C-05<br/>KB curada")] --> NLU
    KB --> DM
    KB --> ALR
    KB --> FICHA
    FICHA --> LLM["C-08<br/>Capa generativa"]
    LLM -->|"JSON crudo"| VAL["C-09<br/>Guardrails y validación"]
    VAL -->|"especialidad válida"| OUT["Orientación final<br/>tipo orientacion"]
    VAL -->|"especialidad inválida"| CAT["Catálogo real"]
    CAT --> OUT
    VAL -->|"emergencia / datos / navegación"| OUT
    OUT --> AUD["C-12<br/>Auditoría"]
    OUT --> MEM["C-06<br/>Sesión y mensajes"]
    ORQ --> APRE["C-13<br/>Aprendizaje de dominios"]
    APRE -->|"dominio nuevo"| KB
    APRE --> MEM

    classDef symbolic fill:#eef2ff,color:#1e1b4b,stroke:#4338ca,stroke-width:2px
    classDef determinist fill:#ede9fe,color:#2e1065,stroke:#6d28d9,stroke-width:2px
    classDef stat fill:#ecfdf5,color:#064e3b,stroke:#047857,stroke-width:2px
    classDef gen fill:#fff7ed,color:#7c2d12,stroke:#ea580c,stroke-width:2px
    classDef guard fill:#fef2f2,color:#7f1d1d,stroke:#dc2626,stroke-width:2px
    classDef core fill:#e0e7ff,color:#1e1b4b,stroke:#4338ca,stroke-width:2.5px
    classDef io fill:#f8fafc,color:#0f172a,stroke:#64748b,stroke-width:1.5px

    class NLU symbolic
    class DM,ALR determinist
    class KB,MEM,AUD stat
    class LLM gen
    class VAL guard
    class ORQ core
    class APRE core
    class IN,Q,FICHA,CTX,EMG,OUT,CAT io
```

### 2.3.1 Explicación de los componentes del núcleo

El núcleo no es “un modelo que responde”. Es un **pipeline de 13 componentes** con responsabilidades separadas. Cada uno tiene una función, una entrada/salida y un límite explícito.

| Componente | Qué hace | Por qué existe | Entrada → Salida | Límite |
|---|---|---|---|---|
| **C-01 Orquestador** | Recibe la consulta, recupera estado, decide el flujo, cierra y persiste. | Es el único que conoce el orden completo del turno. | Consulta + sesión → respuesta estructurada | No decide clínica ni redacta. |
| **C-02 NLU simbólica** | Detecta el dominio con palabras clave, alias, ejemplos y negación por cláusula. | Clasificación reproducible y barata, sin depender del LLM. | Texto → dominio o `None` | No pregunta ni cierra. |
| **C-03 Motor de inferencia** | Máquina de estados: siguiente pregunta, suficiencia, progreso y cierre. | Garantiza 3–5 preguntas y evita repetir. | Estado + KB → pregunta o cierre | No redacta la orientación. |
| **C-04 Motor de alarmas** | Busca señales de alarma con polaridad. | Protege el caso urgente antes de seguir preguntando. | Motivo + respuestas → emergencia | No diagnostica; solo deriva. |
| **C-05 KB simbólica** | Dominios, preguntas, señales, especialidades, pruebas, asociaciones, descartes y ejemplos. | Es la fuente de verdad del conocimiento, versionada y auditable. | Consulta → reglas del dominio | No se entrena; se cura y se versiona. |
| **C-06 Memoria operativa** | Sesiones, mensajes, estado y contexto del paciente. | Permite continuar la conversación y recuperar antecedentes. | Sesión/usuario → estado e historial | No es la base clínica. |
| **C-07 Memoria vectorizada** | Embeddings de Gemini y similitud coseno (opcional). | Es una capacidad de búsqueda semántica; no se usa en la ficha actual. | Texto → vector (solo si Gemini está disponible) | No se consume en el flujo clínico; el LLM actual es OpenCode. |
| **C-08 Capa generativa** | Redacta la orientación con OpenCode y el catálogo. | Aporta lenguaje natural y síntesis. | Ficha clínica → JSON crudo | No decide preguntas, botón ni ruta. |
| **C-09 Guardrails** | Valida esquema, catálogo, alcance y salida; sanea texto. | Evita alucinaciones, fugas y respuestas peligrosas. | JSON del modelo → respuesta segura | No genera contenido clínico. |
| **C-10 php_client** | GET de solo lectura a `/Api/...`. | Integra catálogo, pacientes y controles sin acoplarse a MySQL. | Endpoint + headers → JSON | No escribe ni crea pacientes. |
| **C-11 Tools** | Herramientas de solo lectura para el modelo. | Permite consultar doctores, datos y controles bajo demanda. | Argumentos → datos | Solo lectura; sin acciones clínicas. |
| **C-12 Auditoría** | Evidencia, outbox y trazas con latencia y modelo. | Hace el sistema trazable y revisable. | Evento del turno → registro append-only | No bloquea la respuesta. |
| **C-13 Aprendizaje** | Crea dominios nuevos desde el flujo general, con filtros y reversión. | El conocimiento crece sin reentrenar el modelo. | Cierre + bloque `dominio_aprendido` → dominio + `kb_version` | No reentrena; no aprende datos de pacientes. |

#### Recorrido de una consulta por los componentes

1. **C-01** recibe la petición y recupera sesión, consulta y turno.
2. **C-09** aplica `guard.detectar_ataque`, `alcance.clasificar` y `detectar_benigno`.
3. **C-02** detecta el dominio contra **C-05**.
4. Si hay dominio, **C-03** decide la siguiente pregunta y **C-04** revisa alarmas.
5. **C-06** aporta estado e historial; **C-10/C-11** traen antecedentes si hay cédula; **C-07** es una capacidad opcional que no se consume en la ficha actual.
6. **C-08** redacta la orientación con la ficha y el catálogo.
7. **C-09** valida el JSON, el catálogo y la salida.
8. **C-12** registra evidencia, auditoría y latencia.
9. **C-13** evalúa si el cierre permite aprender un dominio y, si pasa, guarda en KB y publica versión.
10. **C-01** devuelve el JSON y cierra la unidad de trabajo.

#### Las formas de inteligencia del núcleo

| Tipo | Componentes | Qué aporta |
|---|---|---|
| **Simbólica** | C-02, C-04, C-05 | Reglas explícitas, palabras clave, alarmas y conocimiento curado. |
| **Determinista** | C-03 | Máquina de estados reproducible para preguntar y cerrar. |
| **Estadística** | C-07 | Similitud semántica opcional; no se usa en la ficha actual. |
| **Generativa** | C-08 | Lenguaje natural y síntesis de la orientación. |
| **Control** | C-09 | Validación, alcance, saneado y catálogo real. |
| **Aprendizaje** | C-13 | Nuevos dominios sin reentrenar el modelo base. |

#### Lo que el núcleo no hace

- No diagnostica ni receta.
- No escribe en MariaDB ni crea pacientes.
- No reentrena el modelo base.
- No deja que el LLM decida el flujo, el botón o la ruta.
- No usa SQLite como base clínica.

## 2.4 Inventario de componentes

| ID | Componente | Archivo / función | Tipo de inteligencia | Entradas | Salidas |
|---|---|---|---|---|---|
| **C-01** | Orquestador de diálogo | `main.py:_procesar`, `_flujo_cuestionario`, `_flujo_general`, `_cierre_general`, `_finalizar` | Híbrida (coordina reglas y LLM) | Consulta, sesión, usuario, historial | Respuesta estructurada |
| **C-02** | Comprensión simbólica / detección de dominio | `ai/cuestionario.py:detectar_dominio`, `_similitud_ejemplos` | Simbólica + estadística léxica | Texto libre | Clave de dominio o `None` |
| **C-03** | Motor de inferencia del cuestionario | `ai/cuestionario.py:proxima_pregunta`, `registrar_respuesta`, `es_suficiente`, `progreso` | Determinista (máquina de estados) | Estado de la sesión y KB | Siguiente pregunta o cierre |
| **C-04** | Motor de alarmas | `ai/cuestionario.py:hay_alarma` | Simbólica (reglas) | Motivo y respuestas | Booleano de emergencia |
| **C-05** | Base de conocimiento curada y aprendida | `storage/schema.sql`, `storage/conocimiento.py`, `storage/dominios_aprendidos.py`; `knowledge/*.json` como semilla | Conocimiento declarativo | — | Dominios, preguntas, señales, pruebas |
| **C-06** | Memoria operativa | `storage/sesiones.py`, `storage/memoria.py` | Persistencia | Sesión, usuario, paciente | Estado, historial, resúmenes |
| **C-07** | Memoria vectorizada (opcional) | `ai/embeddings.py`, `storage/memoria.py` | Estadística opcional (Gemini) | Texto de resumen o consulta | Vector y ranking; no se consume en la ficha actual |
| **C-08** | Capa generativa (OpenCode) | `ai/openai_compatible.py`, `ai/proveedores.py`, `guia.md`; `ai/gemini.py` queda como legado/fallback | Generativa (LLM) | Ficha clínica o consulta + historial | JSON `RespuestaOrientacion` |
| **C-09** | Guardrails, alcance y validación | `ai/schemas.py`, `ai/comun.py:validar_respuesta`, `ai/alcance.py`, `ai/guard.py` | Simbólica (validación y seguridad) | JSON del modelo y texto del usuario | Respuesta corregida, segura y dentro de alcance |
| **C-10** | Adaptador de integración PHP | `tools/php_client.py` | Integración (solo GET) | Endpoint y headers | JSON de PHP o `None` |
| **C-11** | Herramientas de solo lectura | `tools/clinica.py:TOOLS` | Tool calling | Argumentos de la herramienta | Datos clínicos o directorio |
| **C-12** | Auditoría | `storage/auditoria.py` | Trazabilidad | Evento de consulta | Registro append-only |
| **C-13** | Aprendizaje de dominios | `ai/dominios.py`, `storage/dominios_aprendidos.py` | Simbólica + generativa acotada | Cierre de entrevista general y bloque `dominio_aprendido` | Dominio, preguntas, palabras, señales y `kb_version` |

> **C-14 (fuera del runtime):** `scripts/evaluar_componente.py` es un componente de verificación, no de ejecución. No se dibuja en la arquitectura de runtime; se documenta en `docs/12` y `docs/evaluacion/`.

## 2.5 ¿Dónde se evidencia la inteligencia?

| Mecanismo | Implementación | Qué aporta | Límite de diseño |
|---|---|---|---|
| **Clasificación simbólica** | Coincidencia normalizada de palabras clave y similitud Jaccard ≥ 0,6 con ejemplos, evaluada por cláusula para respetar la negación. | Clasifica el motivo en un dominio sin depender del LLM; es reproducible. | Si la frase no comparte tokens ni palabras clave, cae al flujo general. |
| **Aprendizaje incremental** | `aprender_ejemplo` y `aprender_palabras` escriben en SQLite para uso explícito; `POST /conocimiento` crea propuestas revisables. Al cerrar el flujo general, `ai/dominios.py` puede crear un dominio completo y `storage/dominios_aprendidos.py` lo publica; `POST /dominios/{clave}/revertir` lo desactiva. | MIDI mejora el reconocimiento con el uso real, sin reentrenar el modelo. | Las propuestas requieren aprobación; el dominio aprendido se puede revertir y `aprendido.json` es solo semilla de migración. |
| **Máquina de estados** | `nueva_sesion`, `proxima_pregunta`, `registrar_respuesta`, `es_suficiente`, `progreso`. | Garantiza 3–5 preguntas, evita repetir y permite mostrar progreso. | Las preguntas son finitas y curadas por dominio. |
| **Razonamiento por reglas** | `hay_alarma`, `especialidad_candidata`, `resumen_contexto`, `construir_ficha`. | Aplica criterios clínicos explícitos y auditables. | No sustituye el juicio médico. |
| **Recuperación de contexto** | `_resolver_paciente`, `_cargar_contexto`, `php_client`. | Personaliza la orientación con controles y patologías reales. | Solo lectura; depende de la disponibilidad de PHP. |
| **Memoria semántica (opcional)** | `embeddings.embed` con Gemini, `memoria.buscar_similares`, similitud coseno. | Permite búsqueda semántica por significado. | No se usa en la ficha actual: el flujo prioriza la memoria exacta por usuario/paciente. Gemini no es el LLM. |
| **Generación controlada** | Prompt `guia.md` + catálogo real + esquema Pydantic + `validar_respuesta`. | Redacta una orientación natural sin inventar especialidades. | El modelo no decide el botón ni la ruta; eso lo hace FastAPI. |
| **Cadena de respaldo (opcional)** | `ProveedorFallback` y modelos de respaldo. | Mantiene el servicio ante 503, 429 o timeout. | El despliegue actual usa OpenCode sin fallback configurado. |

## 2.6 Flujo de datos de una consulta

| Paso | Acción | Componente | Persistencia |
|---:|---|---|---|
| 1 | El navegador envía la consulta al proxy PHP. | Canal | — |
| 2 | PHP agrega API key y headers de usuario y llama a `/orientar`. | Exposición | — |
| 3 | FastAPI valida la API key y recupera la sesión. | `verificar_api_key`, `sesiones` | SQLite |
| 4 | Se recupera el historial reciente y se registra el mensaje del usuario. | `historial_para_gemini`, `agregar_mensaje` | SQLite |
| 5 | Se detecta el dominio clínico. | `detectar_dominio` | — |
| 6 | Se evalúan señales de alarma; si hay una, se responde emergencia. | `hay_alarma` | — |
| 7 | Si no hay alarma, se resuelve el paciente y se carga su contexto. | `_resolver_paciente`, `_cargar_contexto` | SQLite / PHP |
| 8 | Se elige la siguiente pregunta o se cierra el cuestionario. | `proxima_pregunta`, `es_suficiente` | — |
| 9 | Se construye la ficha clínica. | `construir_ficha` | — |
| 10 | El proveedor de IA redacta la orientación. | `proveedor.orientar` | — |
| 11 | Se valida el JSON contra el esquema y el catálogo. | `RespuestaOrientacion`, `validar_respuesta` | — |
| 12 | Se agrega la acción sugerida. | `_accion`, `construir_accion` | — |
| 13 | Se calculan confianza, muestra dorada y decisión de revisión. | `ai/confianza.py`, `contar_negaciones` | — |
| 14 | Se guardan evidencia, mensaje, validación (si aplica), cierre y outbox de auditoría en una unidad de trabajo. | `storage/evidencia.py`, `storage/auditoria.py` | SQLite |
| 15 | Se devuelve el JSON al proxy y se pinta en el chat. | Exposición / canal | — |

> **Nota de seguridad:** antes del paso 5, `guard.detectar_ataque()` bloquea ataques y devuelve `fuera_de_alcance`. Después, `ai/alcance.py` clasifica temas benignos y `guard.detectar_benigno()` cubre formatos, código o traducción; ambos devuelven `aclaracion`. Al final, `guard.sanitizar_respuesta()` sanea la salida completa.

### 2.6.1 Lectura técnica paso a paso

1. **Entrada y autenticación.** El navegador llama a `Chat/preguntar` en PHP. `ControllerChat` valida sesión y CSRF, arma `{consulta, session_id, peticion_id}` con un UUID v4 y envía `X-API-Key`, `X-Usuario-Id`, `X-Usuario-Rol` y `X-Usuario-Nombre` a `POST /orientar`. FastAPI compara la API key con `secrets.compare_digest`.

2. **Idempotencia.** Si el `peticion_id` ya existe en `turno`, FastAPI devuelve `turno.respuesta_json` sin volver a llamar al LLM. Si el `peticion_id` pertenece a otra sesión, responde `409`.

3. **Sesión, consulta y turno.** `sesiones.obtener_sesion` recupera `estado_json`; `obtener_o_crear_consulta` abre o reutiliza la consulta; `crear_turno` asigna `seq` y guarda el texto del usuario. Todo el estado del cuestionario viaja en `estado` (dominio, respuestas, pregunta pendiente, QA general, registro de paciente).

4. **Tres capas antes del LLM.** `guard.detectar_ataque` bloquea inyección, extracción del prompt, cambio de rol, jailbreak y exfiltración. `alcance.clasificar` detecta saludos y temas benignos por categoría. `guard.detectar_benigno` cubre formatos, código, traducción y temas técnicos que `alcance` no clasifica. Un ataque devuelve `fuera_de_alcance`; un tema benigno, `aclaracion`.

5. **Detección de dominio.** `cuestionario.detectar_candidatos` recorre la KB SQLite. Si una palabra clave canónica aparece en el texto, el score es 1,0. Si no, calcula similitud Jaccard entre cláusulas y ejemplos; el umbral es 0,60. La negación se evalúa por cláusula: «no me duele el pecho» no activa dolor torácico, pero «no tengo fiebre, me duele el pecho» sí. Los alias se resuelven por `valor_normalizado`.

6. **Cuestionario determinista.** Si hay dominio, `nueva_sesion` crea el estado con el motivo. `_flujo_cuestionario` registra la respuesta pendiente, evalúa alarmas, intenta resolver al paciente por cédula, y decide: si `es_suficiente` o se alcanzó `max_preguntas`, llama a `_finalizar`; si no, `proxima_pregunta` devuelve la siguiente y se responde `aclaracion` con `progreso = preguntas_hechas / min_preguntas`.

7. **Alarma primero.** `hay_alarma` busca señales del dominio con polaridad; una señal positiva devuelve `emergencia` sin más preguntas ni botón. Esto ocurre antes de identificar al paciente para no retrasar la derivación.

8. **Flujo general y cierre.** Si no hay dominio, `_flujo_general` usa el LLM con el historial. Se cierra a las 5 preguntas, cuando el usuario escribe una orden de cierre («finalizaron las preguntas», «ya terminé», «cierra») o cuando el modelo concluye antes. En los tres casos se envía la directiva de cierre y se pide el bloque `dominio_aprendido`; el flujo general no pinta barra de progreso.

9. **Aprendizaje gobernado.** `ai/dominios.construir_candidato` exige motivo clínico, 3 preguntas (reales o propuestas por el modelo), nombre válido, especialidad médica, palabras clave y que la cobertura no supere 0,65 respecto de un dominio existente. Si pasa, `storage/dominios_aprendidos.registrar` inserta el dominio y sus tablas hijas en una transacción, y `publicar` crea una `kb_version` con hash. Si no pasa, el log registra `Dominio no aprendido (session=...): <motivo>`.

10. **Llamada al LLM y validación.** El proveedor recibe `guia.md`, el catálogo real, el historial y la ficha. La respuesta se pide en JSON mode. Si llega vacía o `{}`, se reintenta con una instrucción correctiva; si sigue inválida, se prueba el siguiente modelo o proveedor. `validar_respuesta` corrige el esquema, vacía `observacion`, normaliza `fuera_de_alcance` y comprueba que la especialidad exista en el catálogo.

11. **Acción y confianza.** FastAPI —no el modelo— construye `accion_sugerida`: para orientación, «Agendar cita» con ruta directa `/Citas/citas`; para catálogo, «Ver catálogo completo». `ai/confianza.py` calcula seis componentes y decide revisión; la muestra dorada del 5 % fuerza revisión por `turno_id`.

12. **Persistencia y respuesta.** Una sola `unidad_de_trabajo` guarda estado, mensaje, evidencia, validación (si aplica), cierre de consulta y `auditoria_outbox`. El relay mueve el outbox a `auditoria` con `INSERT OR IGNORE`. La respuesta incluye `consulta_id`, `turno_id`, `mensaje_id`, `peticion_id`, el JSON `RespuestaOrientacion`, el aviso fijo `aviso_ia` y `explicacion` (confianza, banda, seis componentes, margen, motivo de revisión, dominio y candidatos).

13. **Fallo controlado.** Si la unidad de trabajo falla, se revierte y se devuelve `503` reintentable con el mismo `peticion_id`. Si el proveedor falla, se usa la cadena de respaldo; si todos fallan, se devuelve una respuesta de derivación y se registra el error.

## 2.7 Diagramas de secuencia

### 2.7.1 Orientación clínica

```mermaid
sequenceDiagram
    autonumber
    participant U as Usuario
    participant PHP as ControllerChat (PHP)
    participant API as FastAPI /orientar
    participant ORQ as Orquestador MIDI
    participant KB as KB SQLite
    participant SQL as SQLite MIDI
    participant CLI as php_client
    participant LLM as OpenCode (LLM actual)

    U->>PHP: POST Chat/preguntar
    PHP->>API: POST /orientar + peticion_id + headers
    API->>API: verificar_api_key + idempotencia
    API->>SQL: sesión, consulta, turno, historial
    API->>API: guard.detectar_ataque / alcance / benigno
    API->>ORQ: _procesar(consulta, historial, estado, usuario)

    ORQ->>KB: detectar_dominio(consulta)
    alt Dominio conocido
        ORQ->>KB: evaluar alarma
        alt Alarma positiva
            ORQ-->>API: respuesta emergencia
        else Sin alarma
            ORQ->>CLI: buscar_paciente / controles / patologías
            CLI->>PHP: GET /Api/...
            PHP-->>CLI: JSON de solo lectura
            CLI-->>ORQ: contexto clínico
            ORQ->>KB: siguiente pregunta
            alt Información insuficiente
                ORQ-->>API: aclaracion + progreso
            else Información suficiente
                ORQ->>LLM: ficha clínica + catálogo
                LLM-->>ORQ: JSON RespuestaOrientacion
            end
        end
    else Sin dominio
        ORQ->>LLM: consulta + historial
        LLM-->>ORQ: JSON RespuestaOrientacion
    end

    ORQ->>ORQ: validar catálogo + acción /Citas/citas
    API->>SQL: UoW: estado + mensaje + evidencia + validación + outbox
    API-->>PHP: JSON RespuestaOrientacion
    PHP-->>U: render del chat y botón
```

### 2.7.2 Aprendizaje de dominio

```mermaid
sequenceDiagram
    autonumber
    participant U as Usuario
    participant PHP as PHP
    participant API as FastAPI
    participant ORQ as Orquestador
    participant LLM as OpenCode (LLM actual)
    participant KB as KB SQLite
    participant SQL as SQLite MIDI

    U->>PHP: síntoma sin dominio
    PHP->>API: POST /orientar + peticion_id
    API->>ORQ: _flujo_general
    ORQ->>LLM: consulta + historial
    LLM-->>ORQ: aclaracion / orientacion
    alt Cierre: 5 preguntas, orden de cierre o conclusión temprana
        ORQ->>LLM: directiva de cierre + dominio_aprendido
        LLM-->>ORQ: bloque dominio_aprendido
        ORQ->>ORQ: construir_candidato (filtros + dedupe 0.65)
        alt Pasa los filtros
            ORQ->>KB: registrar dominio + preguntas + palabras + señales
            ORQ->>KB: publicar kb_version
            ORQ->>SQL: dominio_aprendido (auditoría)
        else Rechazado
            ORQ->>ORQ: log "Dominio no aprendido: motivo"
        end
    end
    API-->>PHP: respuesta
    PHP-->>U: orientación o pregunta
```

### 2.7.3 Registro de paciente

```mermaid
sequenceDiagram
    autonumber
    participant U as Usuario
    participant API as FastAPI
    participant ORQ as Orquestador
    participant LLM as OpenCode (LLM actual)
    participant PHP as ControllerPacientes

    U->>API: "registrar un paciente"
    API->>ORQ: _pide_registro = true
    ORQ->>LLM: consulta + historial
    LLM-->>ORQ: aclaracion (siguiente dato)
    ORQ->>ORQ: sin acción clínica, progreso 0
    API-->>U: pregunta por el dato
    U->>API: datos del paciente
    ORQ->>LLM: datos + historial
    LLM-->>ORQ: registro_paciente + paciente_borrador
    API-->>U: borrador + botón "Registrar paciente"
    U->>PHP: clic Registrar paciente
    PHP->>PHP: guardarDesdeChatbot (sesión + CSRF)
    PHP-->>U: paciente creado
```

> MIDI no escribe en la base clínica. El borrador se confirma en PHP con `ControllerPacientes::guardarDesdeChatbot`.

## 2.8 Decisiones de arquitectura

| ID | Decisión | Justificación | Consecuencia |
|---|---|---|---|
| **DA-01** | Separar el motor determinista del LLM. | El LLM no decide cuándo preguntar ni cuándo terminar; eso hace el cuestionario. | Respuestas más reproducibles y auditables. |
| **DA-02** | Inyectar el catálogo real en el prompt y validarlo después. | Evita sugerir especialidades inexistentes. | Si el catálogo no está disponible, el prompt pide `derivar`; si el modelo sugiere una especialidad inexistente, se degrada a `catalogo`. |
| **DA-03** | No escribir en MariaDB. | MIDI es un componente de orientación, no el sistema de registro clínico. | Toda escritura clínica queda en PHP. |
| **DA-04** | Persistir KB, sesiones, consulta/turno, evidencia, memoria y auditoría en SQLite. | Aísla al componente y evita acoplamiento con la base clínica. | Requiere respaldo y retención propios. |
| **DA-05** | Usar OpenCode como proveedor actual, con fallback opcional. | Un pico de demanda o cuota no debe tumbar la demo; el fallback se configura si se necesita. | Si no se configura fallback, una caída de OpenCode degrada la respuesta. |
| **DA-06** | Validar la salida con Pydantic y reglas de catálogo. | El modelo puede alucinar o devolver JSON inválido. | Se devuelve una respuesta controlada en lugar de un error. |
| **DA-07** | Decidir el botón de acción en FastAPI, no en el modelo. | Evita rutas inventadas o acciones no autorizadas. | El botón va directo a `/Citas/citas`; no preselecciona especialidad porque el PHP no lee `?especialidad=`. |
| **DA-08** | Mantener herramientas de solo lectura. | Reduce el riesgo de acciones clínicas no autorizadas. | El alta de paciente se confirma en PHP (`ControllerPacientes::guardarDesdeChatbot`) y la cita se gestiona en el módulo existente. |
| **DA-09** | Aprendizaje gobernado de dominios. | El LLM propone, pero las reglas deciden: filtros, deduplicación 0,65, auditoría y reversión. | El conocimiento crece sin reentrenar y se puede revertir. |
| **DA-10** | Rutas directas a módulos. | El frontend histórico no lee `?especialidad=`; una URL con query rompía la redirección. | El botón de cita va a `/Citas/citas`, sin parámetros. |

## 2.9 Requisitos no funcionales asociados

| ID | Requisito | Cómo se atiende |
|---|---|---|
| **RNF-01** | Seguridad de acceso | `X-API-Key` con comparación en tiempo constante; firma HMAC de identidad en endpoints privilegiados. |
| **RNF-02** | Privacidad | MIDI no escribe en la base clínica; la auditoría es local y debe tener retención controlada. |
| **RNF-03** | Disponibilidad | OpenCode con timeouts y fallback opcional. |
| **RNF-04** | Rendimiento | Caché de catálogo de 10 minutos, embeddings en segundo plano y límite de historial. |
| **RNF-05** | Trazabilidad | Auditoría append-only con modelo, latencia, dominio y respuesta. |
| **RNF-06** | Consistencia del contrato | Esquema `RespuestaOrientacion` y validación defensiva. |
| **RNF-07** | Mantenibilidad | KB en SQLite (JSON solo como semilla), rutas en `config/modulos.py`, proveedores intercambiables. |
| **RNF-08** | Explicabilidad | Reglas explícitas, catálogo real y lenguaje no diagnóstico. |

## 2.10 Límites y observaciones para la defensa

| Tema | Estado actual | Implicación |
|---|---|---|
| Diagnóstico | Prohibido por prompt y por diseño. | MIDI orienta y deriva; no diagnostica ni receta. |
| Escritura clínica | No existe desde FastAPI. | El alta de paciente se confirma en PHP (`ControllerPacientes::guardarDesdeChatbot`); la cita se gestiona en el módulo existente. |
| Disponibilidad de citas | No se consulta dentro del chat. | El botón abre `/Citas/citas`; no reserva ni preselecciona. |
| Memoria vectorizada (opcional) | Se escribe en segundo plano con Gemini y se expone por `/memoria/similares`; la ficha no la consume. | `GEMINI_API_KEY` sigue siendo obligatoria en `Settings`; el LLM actual es OpenCode. |
| Aprendizaje | Guarda ejemplos y palabras clave como propuestas y puede crear dominios completos al cerrar el flujo general, incluso desde un mensaje que ya trae las preguntas. | No reentrena el modelo; mejora la clasificación simbólica y el dominio aprendido se puede revertir. |
| Respuesta vacía `{}` | Se reintenta con una instrucción correctiva y luego se prueba el siguiente modelo/proveedor. | Evita el mensaje genérico de fallo cuando el modelo devuelve un objeto vacío. |
| Dependencia externa | PHP y OpenCode. Gemini queda solo para embeddings opcionales y sigue exigiendo `GEMINI_API_KEY` en `Settings`. | Si OpenCode falla, se degrada la orientación; no hay fallback configurado. |
| Auditoría | Append-only local. | Falta definir política formal de retención y borrado. |
| Seguridad de alcance | `guard.detectar_ataque()` y `guard.sanitizar_respuesta()`; `ai/alcance.py` y `guard.detectar_benigno()` para temas benignos. | La defensa debe explicar la diferencia entre ataque (`fuera_de_alcance`) y tema benigno (`aclaracion`). |
| Identidad | `X-Usuario-*` firmados con HMAC-SHA256 en endpoints privilegiados; `/orientar` acepta headers sin firma mientras `REQUIERE_FIRMA_IDENTIDAD=false`. | La cola de validación y auditoría ya no confían en headers sin firmar. |

## 2.11 Guion breve para la diapositiva

> «La arquitectura separa responsabilidades. El canal y el proxy PHP no contienen inteligencia: solo transportan. FastAPI expone el contrato. El núcleo índigo es donde ocurre la inteligencia: una capa simbólica detecta el dominio, un motor determinista decide qué preguntar, un motor de alarmas protege el caso urgente, una base de conocimiento curada aporta las reglas y una capa generativa redacta la orientación. Antes de responder, los guardrails validan el esquema y el catálogo real. Nada de esto escribe en la base clínica: MIDI lee por HTTP y devuelve un JSON que el sistema PHP pinta.»

## 2.12 Apéndice: fuente PlantUML de la vista por capas

```plantuml
@startuml Arquitectura_MIDI
skinparam shadowing false
skinparam defaultFontName Arial
skinparam rectangle {
  BackgroundColor #F8FAFC
  BorderColor #64748B
}

package "1 · CANAL DE PRESENTACIÓN" {
  [Navegador\nchatModal.js] as UI
  [ControllerChat\nproxy PHP] as PROXY
}

package "2 · EXPOSICIÓN · FastAPI" {
  [POST /orientar] as EP
  [verificar_api_key] as AUTH
  [_datos_usuario] as IDENT
  [API de soporte\n/sesiones · /auditoria\n/conocimiento · /memoria] as AUX
}

package "3 · NÚCLEO INTELIGENTE MIDI" {
  [C-01\nOrquestador] as ORQ
  [C-02\nNLU simbólica] as NLU
  [C-03\nMotor de inferencia] as DM
  [C-04\nMotor de alarmas] as ALR
  database "C-05\nKB curada" as KB
  database "C-06\nMemoria operativa" as MEM
  [C-08\nCapa generativa] as LLM
  [C-09\nGuardrails] as GRD
  [C-12\nAuditoría] as AUD
}

package "4 · INTEGRACIÓN" {
  [C-10\nphp_client GET] as CLI
  [Caché catálogo\nTTL 600 s] as CACHE
  [C-11\nTools solo lectura] as TOOLS
}

package "5 · SISTEMAS EXTERNOS" {
  [CEMJR PHP\nControllerApi] as PHP
  database "MariaDB" as DB
  [OpenCode LLM actual] as IA
}

UI --> PROXY
PROXY --> EP : POST + headers
EP --> AUTH
EP --> IDENT
EP --> ORQ : _procesar
ORQ --> NLU : detectar dominio
NLU --> KB
ORQ --> DM : preguntas
DM --> KB
ORQ --> ALR : alarmas
ALR --> KB
ORQ --> CLI : contexto
CLI --> CACHE
CLI --> PHP : GET /Api
PHP --> DB
ORQ --> MEM
ORQ --> MEM
ORQ --> LLM : ficha
LLM --> IA
LLM --> GRD : JSON
GRD --> EP : respuesta válida
EP --> MEM : estado y mensajes
EP --> AUD
AUD --> MEM
EP --> PROXY : JSON
PROXY --> UI
TOOLS --> CLI
ORQ --> TOOLS

@enduml
```

## 2.13 Apéndice: fuente PlantUML del núcleo inteligente

```plantuml
@startuml Nucleo_Inteligente_MIDI
skinparam shadowing false
skinparam defaultFontName Arial
left to right direction

[Consulta + contexto] as IN
[C-01 Orquestador] as ORQ
[C-02 NLU simbólica] as NLU
[C-03 Motor de inferencia] as DM
[C-04 Motor de alarmas] as ALR
database "C-05 KB curada" as KB
[C-06 Memoria operativa] as MEM
[C-08 Capa generativa] as LLM
[C-09 Guardrails] as GRD
[C-12 Auditoría] as AUD
[C-13 Aprendizaje de dominios] as APRE
[Pregunta al usuario] as Q
[Ficha clínica] as FICHA
[Respuesta de emergencia] as EMG
[Orientación final] as OUT
[Catálogo real] as CAT

IN --> ORQ
ORQ --> NLU
NLU --> DM : dominio
DM --> Q : siguiente pregunta
DM --> FICHA : suficiente
ORQ --> ALR
ALR --> EMG : alarma
KB --> NLU
KB --> DM
KB --> ALR
KB --> FICHA
MEM --> FICHA : contexto
FICHA --> LLM
LLM --> GRD : JSON
GRD --> OUT : válido
GRD --> CAT : especialidad inválida
CAT --> OUT
OUT --> AUD
OUT --> MEM
ORQ --> APRE
APRE --> KB
APRE --> MEM

@enduml
```

## 2.14 Diagramas de actividad, despliegue y zoom ER

### 2.14.1 Actividad: cuestionario guiado

Carriles: Usuario, Sistema PHP y MIDI. La persistencia va como acción de MIDI, no como carril.

```mermaid
flowchart LR
    subgraph U["Usuario"]
        U1["Escribe motivo"]
        U2["Responde pregunta"]
        U3["Recibe orientación"]
    end
    subgraph P["Sistema PHP"]
        P1["Proxy /orientar"]
        P2["Render + botón"]
    end
    subgraph M["MIDI"]
        M0{"¿Dominio activo?"}
        M1["Detectar dominio"]
        M2{"¿Señal de alarma?"}
        M3["Siguiente pregunta"]
        M4{"¿Información suficiente?"}
        M5["Redactar orientación"]
        M6["Guardar turno"]
    end

    U1 --> P1 --> M0
    M0 -->|"no"| M1 --> M2
    M2 -->|"sí"| M5
    M2 -->|"no"| M3 --> P2 --> U2
    U2 -->|"siguiente turno"| P1
    M0 -->|"sí"| M4
    M4 -->|"no"| M3
    M4 -->|"sí"| M5 --> M6 --> P2 --> U3
```

### 2.14.2 Actividad: flujo general y aprendizaje

```mermaid
flowchart LR
    subgraph U["Usuario"]
        U1["Síntoma sin dominio"]
        U2["Responde preguntas"]
        U3["Ordena cerrar"]
        U4["Recibe respuesta"]
    end
    subgraph P["Sistema PHP"]
        P1["Proxy /orientar"]
        P2["Render"]
    end
    subgraph M["MIDI"]
        M1["Flujo general con LLM"]
        M2{"¿Cierre?"}
        M3["Directiva de cierre + bloque"]
        M4{"¿Pasa filtros?"}
        M5["Guardar en KB + publicar"]
        M6["Registrar motivo del rechazo"]
    end

    U1 --> P1 --> M1 --> M2
    M2 -->|"no"| P2 --> U2 --> P1
    U3 --> P1 --> M2
    M2 -->|"sí"| M3 --> M4
    M4 -->|"sí"| M5 --> P2 --> U4
    M4 -->|"no"| M6 --> P2
```

### 2.14.3 Actividad: registro de paciente

```mermaid
flowchart LR
    subgraph U["Usuario"]
        U1["Pide registrar paciente"]
        U2["Dicta datos"]
        U3["Confirma alta"]
    end
    subgraph P["Sistema PHP"]
        P1["Proxy /orientar"]
        P2["Render"]
        P3["guardarDesdeChatbot"]
    end
    subgraph M["MIDI"]
        M1["Modo registro"]
        M2{"¿Datos completos?"}
        M3["Pedir siguiente dato"]
        M4["Borrador + botón"]
    end

    U1 --> P1 --> M1 --> M2
    M2 -->|"no"| M3 --> P2 --> U2 --> P1
    M2 -->|"sí"| M4 --> P2
    P2 --> U3 --> P3
```

### 2.14.4 Despliegue

Nodos: Apache/PHP, FastAPI y SQLite. El proveedor de IA es un servicio externo. No se modela el gestor de proceso ni el navegador.

```mermaid
flowchart LR
    subgraph VPS["VPS"]
        AP["Apache + PHP<br/>CEMJR"]
        FA["FastAPI + uvicorn<br/>127.0.0.1:8000"]
        DB[("SQLite MIDI<br/>storage/midi.db")]
    end
    LLM["OpenCode<br/>LLM actual"]

    AP -->|"POST /orientar"| FA
    FA -->|"GET /Api/..."| AP
    FA --> DB
    FA -->|"HTTPS"| LLM
```

> OpenCode es el LLM actual. SQLite es la persistencia interna de MIDI, no un sistema aparte. El gestor de proceso no es un nodo de arquitectura; se documenta en `docs/06` y `docs/10`.

### 2.14.5 Zoom ER de las tablas de aprendizaje

El detalle de `dominio_aprendido`, `config_aprendizaje` y el ciclo de vida del dominio está en [docs/03 §3.19](./03-base-de-conocimiento-relacional.md#319-zoom-er-tablas-de-aprendizaje).
