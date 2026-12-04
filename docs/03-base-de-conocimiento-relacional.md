---
title: "Base de conocimiento de MIDI — modelo de tablas y relaciones"
subtitle: "Sistema CEM Jehová Rafa · Componente inteligente"
version: "1.1"
date: "2026-12-03"
---

# 3. Base de conocimiento: tablas y relaciones

## 3.1 Ficha del diagrama

| Elemento | Detalle |
|---|---|
| **Nombre** | Modelo relacional de la base de conocimiento de MIDI |
| **Tipo** | Diagrama entidad-relación (ER) + diccionario de datos |
| **Propósito** | Presentar las tablas que conforman la base de conocimiento, sus llaves, cardinalidades y reglas de integridad |
| **Alcance** | Conocimiento curado y aprendido, identidad `consulta`/`turno`, evidencia, validación, propuestas, memoria, auditoría y tablas sombra |
| **Nivel** | Modelo lógico-relacional implementado |
| **Fuente** | `storage/schema.sql`, `storage/migrations/*.sql`, `storage/db.py`, `storage/conocimiento.py`, `storage/dominios_aprendidos.py`, `knowledge/*.json` (semilla) |

## 3.2 Dos planos de conocimiento

MIDI separa el conocimiento en dos planos que se complementan:

| Plano | Qué contiene | Implementación actual | Uso |
|---|---|---|---|
| **Plano 1 — Conocimiento curado y aprendido** | Dominios clínicos, preguntas, palabras clave, señales de alarma, especialidades, pruebas, asociaciones, hallazgos a descartar, ejemplos y versiones de KB. | Tablas SQLite de `storage/schema.sql` + migración `004`. `knowledge/*.json` es solo semilla de migración y respaldo de arranque. | Alimenta la detección de dominio, el cuestionario, la ficha clínica y el aprendizaje. |
| **Plano 2 — Conocimiento operativo** | Sesiones, mensajes, consultas, turnos, evidencia, validación, propuestas, memoria, auditoría y outbox. | Tablas SQLite en `storage/midi.db` (esquema base + migraciones `001`–`003`). | Conserva el estado de la conversación, la identidad del caso, la trazabilidad y la memoria por usuario/paciente. |

> **Estado de implementación (2026-12-03):** el plano 1 está desplegado como tablas SQLite. `scripts/seed_kb.py` migra los JSON una sola vez y publica una `kb_version` con snapshot y hash SHA-256. El runtime lee la KB activa con `storage/conocimiento.py`; no vuelve a abrir los JSON salvo como respaldo de arranque. Cada tabla de lista tiene `activo` y `estado`, y las palabras/señales conservan alias con `alias_de`. La identidad `consulta`/`turno` añade idempotencia por `peticion_id` y separa el caso clínico de la sesión de chat.

### 3.2.1 Mapeo del modelo anterior al implementado

| Modelo anterior | Implementación actual |
|---|---|
| `dominio` | `dominio` (+ `id`, `origen`, `confianza`, `creado_en`, `actualizado_en`) |
| `dominio_palabra_clave` | `dominio_palabra_clave` (+ `alias_de`, `origen`, `activo`, `estado`) |
| `dominio_senal_alarma` | `dominio_senal_alarma` (+ `alias_de`, `origen`, `activo`, `estado`) |
| `dominio_pregunta` | `dominio_pregunta` (+ `orden`, `activo`, `estado`) |
| `dominio_especialidad` / catálogo | `dominio_especialidad` (nombre normalizado); el catálogo real se consulta a PHP y se cachea en memoria, no se persiste |
| `dominio_prueba`, `dominio_asociacion`, `dominio_descartar` | mismas tablas + `orden`, `activo`, `estado` |
| Conocimiento aprendido en JSON | `dominio_ejemplo` y `dominio_palabra_clave` con `origen = 'aprendido'`; `dominio_aprendido` registra la procedencia |
| Versión de conocimiento implícita | `kb_version` + `kb_version_item` (snapshot y hash) |
| Sesión de chat como caso | `sesiones` (chat) + `consulta` / `turno` (caso clínico) |

## 3.3 Diagrama A: base de conocimiento curada y aprendida

> **Lectura:** cada `dominio` concentra las reglas de un motivo clínico. Las entidades hijas almacenan las listas que antes eran arreglos JSON. `kb_version` y `kb_version_item` conservan un snapshot inmutable y auditable. El catálogo de especialidades no se replica: se consulta a PHP y se valida por nombre.

```mermaid
erDiagram
    DOMINIO ||--o{ DOMINIO_PALABRA_CLAVE : "define"
    DOMINIO ||--o{ DOMINIO_SENAL_ALARMA : "alerta"
    DOMINIO ||--o{ DOMINIO_ESPECIALIDAD : "orienta"
    DOMINIO ||--o{ DOMINIO_PRUEBA : "sugiere"
    DOMINIO ||--o{ DOMINIO_ASOCIACION : "asocia"
    DOMINIO ||--o{ DOMINIO_DESCARTAR : "descarta"
    DOMINIO ||--o{ DOMINIO_PREGUNTA : "pregunta"
    DOMINIO ||--o{ DOMINIO_EJEMPLO : "aprende"
    KB_VERSION ||--o{ KB_VERSION_ITEM : "congela"

    DOMINIO {
        int id PK
        string clave UK
        string nombre
        int min_preguntas
        int max_preguntas
        boolean activo
        string origen
        float confianza
        datetime creado_en
        datetime actualizado_en
    }

    DOMINIO_PALABRA_CLAVE {
        int id PK
        int dominio_id FK
        string valor
        string valor_normalizado
        string origen
        boolean activo
        string estado
        int alias_de FK
        datetime creado_en
    }

    DOMINIO_SENAL_ALARMA {
        int id PK
        int dominio_id FK
        string valor
        string valor_normalizado
        string origen
        boolean activo
        string estado
        int alias_de FK
        datetime creado_en
    }

    DOMINIO_PREGUNTA {
        int id PK
        int dominio_id FK
        string clave
        string texto
        int orden
        boolean activo
        string estado
        datetime creado_en
    }

    DOMINIO_ESPECIALIDAD {
        int id PK
        int dominio_id FK
        string nombre
        string nombre_normalizado
        int orden
        boolean activo
        string estado
        datetime creado_en
    }

    DOMINIO_PRUEBA {
        int id PK
        int dominio_id FK
        string nombre
        string nombre_normalizado
        int orden
        boolean activo
        string estado
        datetime creado_en
    }

    DOMINIO_ASOCIACION {
        int id PK
        int dominio_id FK
        string valor
        string valor_normalizado
        int orden
        boolean activo
        string estado
        datetime creado_en
    }

    DOMINIO_DESCARTAR {
        int id PK
        int dominio_id FK
        string valor
        string valor_normalizado
        int orden
        boolean activo
        string estado
        datetime creado_en
    }

    DOMINIO_EJEMPLO {
        int id PK
        int dominio_id FK
        string texto
        string texto_normalizado
        string origen
        string creado_por
        boolean activo
        string estado
        datetime creado_en
    }

    KB_VERSION {
        int id PK
        string descripcion
        string autor
        string hash UK
        string normalizer_version
        text snapshot_json
        datetime creada_en
        boolean activa
    }

    KB_VERSION_ITEM {
        int id PK
        int kb_version_id FK
        string tipo
        int elemento_id
        int dominio_id
        string clave
        string valor
        string valor_normalizado
        string estado
        int alias_de
    }
```

## 3.4 Diagrama B: base de conocimiento operativa

> **Lectura:** `sesiones` guarda la ficha del cuestionario en `estado_json`; `mensajes` conserva el historial y se enlaza con `consulta`/`turno`. `consulta` y `turno` separan el caso clínico de la sesión de chat. `evidencia_turno` guarda la ficha, los hashes, la confianza y la decisión de revisión. `validacion` y `propuesta_conocimiento` implementan la revisión posterior. `auditoria_outbox` alimenta la auditoría append-only.

```mermaid
erDiagram
    SESIONES ||--o{ MENSAJES : "agrupa"
    SESIONES ||--o{ CONSULTA : "abre"
    CONSULTA ||--o{ TURNO : "encadena"
    TURNO ||--o| EVIDENCIA_TURNO : "produce"
    TURNO ||--o{ TURNO_DOMINIO_CANDIDATO : "evalua"
    CONSULTA ||--o{ VALIDACION : "recibe"
    VALIDACION ||--o{ VALIDACION_EVENTO : "registra"
    VALIDACION ||--o{ PROPUESTA_CONOCIMIENTO : "genera"

    SESIONES {
        string session_id PK
        string id_usuario
        text estado_json
        datetime creada_en
        datetime actualizada_en
    }

    MENSAJES {
        int id PK
        string session_id FK
        datetime ts
        string rol
        text texto
        int consulta_id
        int turno_id
    }

    CONSULTA {
        int id PK
        string session_id FK
        string id_usuario
        string flujo
        int dominio_id FK
        string id_paciente
        string estado
        string motivo_cierre
        datetime creada_en
        datetime cerrada_en
    }

    TURNO {
        int id PK
        int consulta_id FK
        int seq
        string peticion_id UK
        string rol
        text texto
        string tipo_respuesta
        string origen_respuesta
        boolean degradado
        text respuesta_json
        datetime creado_en
    }

    EVIDENCIA_TURNO {
        int id PK
        int turno_id UK
        int consulta_id FK
        text resumen_ficha
        string ficha_hash
        text respuesta_final
        string respuesta_hash
        int kb_version_id FK
        string prompt_version
        string prompt_hash
        string modelo
        int catalogo_id
        string catalogo_nombre
        string scoring_version
        string detector_version
        string alarm_version
        float confianza_total
        boolean revision_requerida
        string motivo_revision
        datetime creada_en
    }

    VALIDACION {
        int id PK
        int consulta_id FK
        int evidencia_turno_id UK
        string estado
        string asignado_a
        datetime tomado_en
        datetime expira_en
        int version
        string decision
        string motivo_codigo
        text comentario
        datetime creada_en
        datetime actualizada_en
    }
```

## 3.5 Diagrama C: relaciones entre ambos planos

> **Lectura:** las líneas punteadas representan relaciones lógicas por valor (no todas son FK físicas). El dominio de la KB se referencia desde `consulta` y `auditoria`; la especialidad sugerida se contrasta con el catálogo real; la sesión se relaciona con sus mensajes, consultas y memoria por usuario/paciente.

```mermaid
flowchart LR
    subgraph KB["PLANO 1 · CONOCIMIENTO CURADO"]
        D["dominio"]
        P["dominio_pregunta"]
        DE["dominio_especialidad"]
        EA["dominio_ejemplo"]
        KV["kb_version"]
        D --> P
        D --> DE
        D --> EA
        D --> KV
    end

    subgraph OP["PLANO 2 · CONOCIMIENTO OPERATIVO"]
        S["sesiones"]
        M["mensajes"]
        C["consulta"]
        T["turno"]
        E["evidencia_turno"]
        V["validacion"]
        A["auditoria"]
        MEM["memorias"]
        S --> M
        S --> C
        C --> T
        T --> E
        C --> V
        S --> A
    end

    D -.->|"consulta.dominio_id"| C
    D -.->|"auditoria.dominio"| A
    P -.->|"estado_json.respuestas"| S
    DE -.->|"especialidad_sugerida"| A
    E -.->|"kb_version_id"| KV
    S -.->|"id_usuario + id_paciente"| MEM

    classDef kb fill:#eef2ff,color:#1e1b4b,stroke:#4338ca,stroke-width:2px
    classDef op fill:#ecfdf5,color:#064e3b,stroke:#047857,stroke-width:2px
    class D,P,DE,EA,KV kb
    class S,M,C,T,E,V,A,MEM op
```

### 3.5.1 Inventario de tablas

| ID | Tabla / entidad | Plano | Propósito | Implementación actual |
|---|---|---|---|---|
| **TAB-01** | `dominio` | 1 · Curado/aprendido | Entidad raíz del conocimiento clínico. | SQLite (`schema.sql`) |
| **TAB-02** | `dominio_palabra_clave` | 1 · Curado/aprendido | Palabras que activan la detección del dominio. | SQLite |
| **TAB-03** | `dominio_senal_alarma` | 1 · Curado/aprendido | Señales que derivan a emergencia. | SQLite |
| **TAB-04** | `dominio_pregunta` | 1 · Curado/aprendido | Preguntas del cuestionario guiado. | SQLite |
| **TAB-05** | `dominio_especialidad` | 1 · Curado/aprendido | Especialidades candidatas y su orden. | SQLite |
| **TAB-06** | `dominio_prueba` | 1 · Curado/aprendido | Pruebas orientativas del dominio. | SQLite |
| **TAB-07** | `dominio_asociacion` | 1 · Curado/aprendido | Posibles asociaciones clínicas. | SQLite |
| **TAB-08** | `dominio_descartar` | 1 · Curado/aprendido | Hallazgos a descartar. | SQLite |
| **TAB-09** | `dominio_ejemplo` | 1 · Curado/aprendido | Frases de ejemplo y aprendizaje. | SQLite |
| **TAB-10** | `kb_version` | 1 · Versionado | Snapshot publicado de la KB. | SQLite |
| **TAB-11** | `kb_version_item` | 1 · Versionado | Ítems congelados de cada versión. | SQLite |
| **TAB-12** | `dominio_aprendido` | 1 · Aprendizaje | Procedencia y reversión de dominios automáticos. | SQLite (`004`) |
| **TAB-13** | `config_aprendizaje` | 1 · Aprendizaje | Umbrales del aprendizaje automático. | SQLite (`004`) |
| **TAB-14** | `sesiones` | 2 · Operativo | Estado de cada conversación. | SQLite |
| **TAB-15** | `mensajes` | 2 · Operativo | Historial de mensajes por sesión. | SQLite |
| **TAB-16** | `consulta` | 2 · Operativo | Caso clínico abierto/cerrado por sesión. | SQLite |
| **TAB-17** | `turno` | 2 · Operativo | Turno idempotente por `peticion_id`. | SQLite |
| **TAB-18** | `evidencia_turno` / `evidencia_componente` / `turno_dominio_candidato` | 2 · Evidencia | Ficha, hashes, confianza y candidatos. | SQLite (`001`) |
| **TAB-19** | `validacion` / `validacion_evento` / `acceso_caso` | 2 · Validación | Cola, lease y trazabilidad de revisión. | SQLite (`001`–`002`) |
| **TAB-20** | `propuesta_conocimiento` | 2 · Propuestas | Cambios de conocimiento pendientes. | SQLite (`002`) |
| **TAB-21** | `memorias` | 2 · Operativo | Resumen y embedding por usuario/paciente. | SQLite |
| **TAB-22** | `auditoria` / `auditoria_outbox` | 2 · Auditoría | Trazabilidad append-only y outbox. | SQLite (`001`) |
| **TAB-23** | `sesion_estado` / `memoria_dato` / `memoria_embedding` / `auditoria_respuesta` | 2 · Sombras | Lectura normalizada mantenida por triggers. | SQLite (`003`) |

## 3.6 Diccionario de datos — Plano 1

### `dominio`

| Columna | Tipo SQLite | Restricción | Descripción |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador interno. |
| `clave` | TEXT | NOT NULL, UNIQUE | Clave estable (`dolor_toracico`, `fiebre`, …). |
| `nombre` | TEXT | NOT NULL | Nombre visible. |
| `min_preguntas` | INTEGER | NOT NULL, default 3 | Mínimo para considerar información suficiente. |
| `max_preguntas` | INTEGER | NOT NULL, default 5 | Máximo antes de cerrar el cuestionario. |
| `activo` | INTEGER | NOT NULL, CHECK 0/1 | Borrado lógico. |
| `origen` | TEXT | NOT NULL, default `seed` | `seed` o `aprendido` (`004`). |
| `confianza` | REAL | NULL | Confianza con la que se aprendió (`004`). |
| `creado_en` | TEXT | NOT NULL | Fecha UTC. |
| `actualizado_en` | TEXT | NOT NULL | Última modificación. |

### `dominio_palabra_clave` / `dominio_senal_alarma`

| Columna | Tipo SQLite | Restricción | Descripción |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador. |
| `dominio_id` | INTEGER | FK → `dominio(id)`, `ON DELETE RESTRICT` | Dominio al que pertenece. |
| `valor` | TEXT | NOT NULL | Palabra, frase o señal. |
| `valor_normalizado` | TEXT | NOT NULL | Texto normalizado para comparar. |
| `origen` | TEXT | `seed` / `aprendido` / `propuesta` | Procedencia. |
| `activo` | INTEGER | NOT NULL, CHECK 0/1 | Borrado lógico. |
| `estado` | TEXT | `pendiente` / `aprobado` / `rechazado` | Solo `aprobado` participa. |
| `alias_de` | INTEGER | FK a la misma tabla, NULL | Alias de una fila canónica. |
| `creado_en` | TEXT | NOT NULL | Fecha UTC. |

Índices únicos parciales: `(dominio_id, valor_normalizado)` para canónicos (`alias_de IS NULL`) y para alias (`alias_de IS NOT NULL`).

### `dominio_pregunta`

| Columna | Tipo SQLite | Restricción | Descripción |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador. |
| `dominio_id` | INTEGER | FK → `dominio(id)` | Dominio. |
| `clave` | TEXT | NOT NULL | Identificador de la pregunta dentro del dominio. |
| `texto` | TEXT | NOT NULL | Texto que se muestra. |
| `orden` | INTEGER | NOT NULL, default 0 | Orden de formulación. |
| `activo` | INTEGER | NOT NULL, CHECK 0/1 | Borrado lógico. |
| `estado` | TEXT | `pendiente` / `aprobado` / `rechazado` | Solo `aprobado` se formula. |
| `creado_en` | TEXT | NOT NULL | Fecha UTC. |

Restricción: `UNIQUE (dominio_id, clave)`.

### `dominio_especialidad`

| Columna | Tipo SQLite | Restricción | Descripción |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador. |
| `dominio_id` | INTEGER | FK → `dominio(id)` | Dominio. |
| `nombre` | TEXT | NOT NULL | Nombre de la especialidad candidata. |
| `nombre_normalizado` | TEXT | NOT NULL | Nombre normalizado para comparar con el catálogo. |
| `orden` | INTEGER | NOT NULL, default 0 | Preferencia. |
| `activo` / `estado` | INTEGER / TEXT | CHECK 0/1 / aprobado | Participación. |
| `creado_en` | TEXT | NOT NULL | Fecha UTC. |

Restricción: `UNIQUE (dominio_id, nombre_normalizado)`. El catálogo real se valida en `ai/cuestionario.especialidad_candidata` y `ai/comun.validar_respuesta`.

### `dominio_prueba` / `dominio_asociacion` / `dominio_descartar`

| Columna | Tipo SQLite | Restricción | Descripción |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador. |
| `dominio_id` | INTEGER | FK → `dominio(id)` | Dominio. |
| `nombre` o `valor` | TEXT | NOT NULL | Prueba (`nombre`) o asociación/descarte (`valor`). |
| `nombre_normalizado` o `valor_normalizado` | TEXT | NOT NULL | Normalización. |
| `orden` | INTEGER | NOT NULL, default 0 | Presentación. |
| `activo` / `estado` | INTEGER / TEXT | CHECK 0/1 / aprobado | Participación. |
| `creado_en` | TEXT | NOT NULL | Fecha UTC. |

Restricción: `UNIQUE (dominio_id, nombre_normalizado)` o `UNIQUE (dominio_id, valor_normalizado)`.

### `dominio_ejemplo`

| Columna | Tipo SQLite | Restricción | Descripción |
|---|---|---|---|
| `id` | INTEGER | PK, AUTOINCREMENT | Identificador. |
| `dominio_id` | INTEGER | FK → `dominio(id)` | Dominio reconocido. |
| `texto` | TEXT | NOT NULL | Frase original. |
| `texto_normalizado` | TEXT | NOT NULL | Frase normalizada. |
| `origen` | TEXT | `seed` / `aprendido` / `propuesta` | Procedencia. |
| `creado_por` | TEXT | NULL | Actor que la incorporó. |
| `activo` / `estado` | INTEGER / TEXT | CHECK 0/1 / aprobado | Participación. |
| `creado_en` | TEXT | NOT NULL | Fecha UTC. |

Restricción: `UNIQUE (dominio_id, texto_normalizado)`. No hay límite de 50 ejemplos en el código actual.

### `kb_version` / `kb_version_item`

| Tabla | Columnas principales | Regla |
|---|---|---|
| `kb_version` | `id`, `descripcion`, `autor`, `hash`, `normalizer_version`, `snapshot_json`, `creada_en`, `activa` | `hash` único; solo una versión puede estar `activa = 1` (índice parcial). |
| `kb_version_item` | `id`, `kb_version_id`, `tipo`, `elemento_id`, `dominio_id`, `clave`, `valor`, `valor_normalizado`, `estado`, `alias_de` | Snapshot inmutable; `tipo` limitado a `palabra`, `senal`, `pregunta`, `especialidad`, `prueba`, `asociacion`, `descartar`, `ejemplo`. |

### `dominio_aprendido` / `config_aprendizaje`

| Tabla | Columnas principales | Regla |
|---|---|---|
| `dominio_aprendido` | `id`, `dominio_id`, `consulta_id`, `evidencia_turno_id`, `motivo`, `especialidad`, `confianza`, `generado_por`, `estado`, `creada_en`, `revertido_en`, `revertido_por` | `estado` en `activo` / `revertido`; permite auditar y revertir sin borrar el dominio. |
| `config_aprendizaje` | `clave` PK, `valor`, `actualizado_en` | Valores por defecto: `activo=1`, `min_preguntas=3`, `similitud_duplicado=0.65`, `max_por_conversacion=1`. |

## 3.7 Diccionario de datos — Plano 2

### `sesiones` / `mensajes`

| Tabla | Columnas principales | Regla |
|---|---|---|
| `sesiones` | `session_id` PK, `id_usuario`, `estado_json`, `creada_en`, `actualizada_en` | `estado_json` conserva la ficha del cuestionario. |
| `mensajes` | `id` PK, `session_id`, `ts`, `rol`, `texto`, `consulta_id`, `turno_id` | `rol` en `user` / `model`; `consulta_id` y `turno_id` son aditivos. |

### `consulta` / `turno`

| Tabla | Columnas principales | Regla |
|---|---|---|
| `consulta` | `id`, `session_id`, `id_usuario`, `flujo`, `dominio_id`, `id_paciente`, `estado`, `motivo_cierre`, `creada_en`, `cerrada_en` | `flujo` en `general` / `cuestionario`; `estado` en `abierta` / `cerrada`; índice único parcial de una consulta abierta por sesión. |
| `turno` | `id`, `consulta_id`, `seq`, `peticion_id`, `rol`, `texto`, `tipo_respuesta`, `origen_respuesta`, `degradado`, `respuesta_json`, `creado_en` | `peticion_id` único; `UNIQUE (consulta_id, seq)`. |

### Evidencia

| Tabla | Columnas principales | Regla |
|---|---|---|
| `evidencia_turno` | `id`, `turno_id`, `consulta_id`, `resumen_ficha`, `ficha_hash`, `respuesta_final`, `respuesta_hash`, `kb_version_id`, `prompt_version`, `prompt_hash`, `modelo`, `catalogo_id`, `catalogo_nombre`, `scoring_version`, `detector_version`, `alarm_version`, `confianza_total`, `revision_requerida`, `motivo_revision`, `creada_en` | `turno_id` UNIQUE; una evidencia por turno. |
| `evidencia_componente` | `id`, `evidencia_id`, `nombre`, `valor`, `peso` | `UNIQUE (evidencia_id, nombre)`. |
| `turno_dominio_candidato` | `id`, `turno_id`, `dominio_id`, `dominio_clave`, `score`, `rank` | `UNIQUE (turno_id, rank)`. |

### Validación y propuestas

| Tabla | Columnas principales | Regla |
|---|---|---|
| `validacion` | `id`, `consulta_id`, `evidencia_turno_id`, `estado`, `asignado_a`, `tomado_en`, `expira_en`, `version`, `decision`, `motivo_codigo`, `comentario`, `creada_en`, `actualizada_en` | `evidencia_turno_id` UNIQUE; lease de 48 h; decisión con versión optimista. |
| `validacion_evento` | `id`, `validacion_id`, `actor_id`, `evento`, `detalle`, `creado_en` | Append-only. |
| `acceso_caso` | `id`, `validacion_id`, `actor_id`, `rol`, `accion`, `creado_en` | `UNIQUE (validacion_id, actor_id, accion)`. |
| `propuesta_conocimiento` | `id`, `consulta_id`, `evidencia_turno_id`, `validacion_id`, `dominio_clave`, `dominio_id`, `tipo`, `clave`, `valor`, `valor_normalizado`, `capa_error`, `estado`, `generado_por`, `aprobado_por`, `motivo_rechazo`, `creada_en`, `resuelta_en` | `tipo` en `palabra` / `senal` / `pregunta` / `ejemplo`; sin autoaprobación. |

### Memoria, auditoría y sombras

| Tabla | Columnas principales | Regla |
|---|---|---|
| `memorias` | `id`, `id_usuario`, `id_paciente`, `resumen`, `datos_json`, `embedding`, `actualizada_en` | `UNIQUE (id_usuario, id_paciente)`. |
| `auditoria` | `id`, `ts`, `session_id`, `usuario_id`, `usuario_rol`, `usuario_nombre`, `paciente_id`, `dominio`, `consulta`, `tipo_respuesta`, `especialidad_sugerida`, `pruebas_sugeridas`, `modelo_usado`, `latencia_ms`, `tools_usadas`, `json_respuesta`, `consulta_id`, `turno_id`, `resultado`, `error_code`, `idempotency_key` | Append-only; `idempotency_key` único. |
| `auditoria_outbox` | `id`, `idempotency_key`, `payload_json`, `creado_en`, `enviado_en` | El relay mueve a `auditoria` con `INSERT OR IGNORE`. |
| `sesion_estado`, `memoria_dato`, `memoria_embedding`, `auditoria_respuesta` | Columnas normalizadas + `*_id` | Sombras mantenidas por triggers de `003`. |

## 3.8 Cardinalidades y relaciones

| Relación | Cardinalidad | Obligatoriedad | Descripción |
|---|---|---|---|
| `dominio` → `dominio_pregunta` | 1 : N | 0..N preguntas por dominio | Cuestionario. |
| `dominio` → `dominio_palabra_clave` | 1 : N | 0..N palabras por dominio | Activación. |
| `dominio` → `dominio_senal_alarma` | 1 : N | 0..N señales por dominio | Emergencia. |
| `dominio` → `dominio_especialidad` | 1 : N | 0..N candidatas | Orientación. |
| `dominio` → `dominio_prueba` / `dominio_asociacion` / `dominio_descartar` | 1 : N | 0..N | Contenido de la ficha. |
| `dominio` → `dominio_ejemplo` | 1 : N | 0..N, sin tope de 50 en código | Aprendizaje. |
| `dominio` → `dominio_aprendido` | 1 : N | 0..N registros | Procedencia y reversión. |
| `consulta` → `turno` | 1 : N | 1..N turnos por consulta | Identidad del caso. |
| `turno` → `evidencia_turno` | 1 : 1 | Máximo una evidencia | Reproducibilidad. |
| `consulta` → `validacion` | 1 : N | 0..N casos | Revisión opcional. |
| `validacion` → `propuesta_conocimiento` | 1 : N | 0..N propuestas | Corrección gobernada. |
| `sesiones` → `mensajes` | 1 : N | 0..N mensajes | Historial. |
| `memorias` | 1 : 1 por usuario/paciente | `UNIQUE (id_usuario, id_paciente)` | Resumen y embedding. |

## 3.9 DDL actual de SQLite

El esquema se compone de tres capas:

1. **Base operativa** en `storage/db.py`: `sesiones`, `mensajes`, `auditoria`, `memorias` (+ columnas aditivas en `_asegurar_columnas`).
2. **Esquema Fase 1** en `storage/schema.sql`: tablas `dominio*`, `kb_version*`, `consulta`, `turno`, `schema_migrations`.
3. **Migraciones** en `storage/migrations/`:
   - `001_evidencia_y_outbox.sql`: `evidencia_turno`, `evidencia_componente`, `turno_dominio_candidato`, `validacion`, `validacion_evento`, `auditoria_outbox` e índice único de auditoría.
   - `002_validaciones_propuestas.sql`: `acceso_caso`, `propuesta_conocimiento`.
   - `003_normalizacion_operativa.sql`: `sesion_estado`, `memoria_dato`, `memoria_embedding`, `auditoria_respuesta`, backfill y triggers.
   - `004_aprendizaje_dominios.sql`: `dominio.origen`, `dominio.confianza`, `dominio_aprendido`, `config_aprendizaje`.

Núcleo base (resumen):

```sql
CREATE TABLE IF NOT EXISTS sesiones (
    session_id TEXT PRIMARY KEY,
    id_usuario TEXT,
    estado_json TEXT NOT NULL DEFAULT '{}',
    creada_en TEXT NOT NULL,
    actualizada_en TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS mensajes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    ts TEXT NOT NULL,
    rol TEXT NOT NULL,
    texto TEXT NOT NULL,
    consulta_id INTEGER,   -- aditivo
    turno_id INTEGER       -- aditivo
);

CREATE TABLE IF NOT EXISTS auditoria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    session_id TEXT,
    usuario_id TEXT,
    usuario_rol TEXT,
    usuario_nombre TEXT,
    paciente_id TEXT,
    dominio TEXT,
    consulta TEXT,
    tipo_respuesta TEXT,
    especialidad_sugerida TEXT,
    pruebas_sugeridas TEXT,
    modelo_usado TEXT,
    latencia_ms INTEGER,
    tools_usadas TEXT,
    json_respuesta TEXT,
    consulta_id INTEGER,       -- aditivo
    turno_id INTEGER,          -- aditivo
    resultado TEXT,            -- aditivo
    error_code TEXT,           -- aditivo
    idempotency_key TEXT       -- aditivo
);

CREATE TABLE IF NOT EXISTS memorias (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_usuario TEXT NOT NULL,
    id_paciente TEXT NOT NULL DEFAULT '',
    resumen TEXT NOT NULL,
    datos_json TEXT,
    embedding TEXT,
    actualizada_en TEXT NOT NULL,
    UNIQUE (id_usuario, id_paciente)
);
```

> El DDL completo y vigente es el de `storage/schema.sql` y `storage/migrations/*.sql`; cualquier cambio debe ir por migración con checksum.

## 3.10 Esquema implementado de la KB

| Tabla | Regla principal |
|---|---|
| `dominio` | `clave` UNIQUE; `activo` 0/1; `origen` seed/aprendido; `confianza` nullable. |
| `dominio_palabra_clave` | FK a `dominio`; `UNIQUE` parcial por `dominio_id, valor_normalizado`; `alias_de` para alias. |
| `dominio_senal_alarma` | FK a `dominio`; misma regla de alias. |
| `dominio_pregunta` | FK a `dominio`; `UNIQUE (dominio_id, clave)`; `orden`. |
| `dominio_especialidad` | FK a `dominio`; `UNIQUE (dominio_id, nombre_normalizado)`. |
| `dominio_prueba` | FK a `dominio`; `UNIQUE (dominio_id, nombre_normalizado)`. |
| `dominio_asociacion` / `dominio_descartar` | FK a `dominio`; `UNIQUE (dominio_id, valor_normalizado)`. |
| `dominio_ejemplo` | FK a `dominio`; `UNIQUE (dominio_id, texto_normalizado)`. |
| `kb_version` | `hash` UNIQUE; índice parcial de una sola versión `activa = 1`. |
| `kb_version_item` | FK a `kb_version` con `ON DELETE CASCADE`. |
| `dominio_aprendido` | FK a `dominio` y `consulta`; `estado` activo/revertido. |
| `config_aprendizaje` | `clave` PK; valores de configuración del aprendizaje. |

## 3.11 Correspondencia JSON → tablas

| Elemento JSON | Tabla destino | Observación |
|---|---|---|
| `dominios.json[clave]` | `dominio` | La clave pasa a `dominio.clave`; `origen = 'seed'`. |
| `.nombre` | `dominio.nombre` | Nombre visible. |
| `.min_preguntas` / `.max_preguntas` | `dominio.min_preguntas` / `max_preguntas` | Reglas de cierre. |
| `.palabras_clave[]` | `dominio_palabra_clave` | `origen = 'seed'`; `valor_normalizado`. |
| `.senal_alarma[]` | `dominio_senal_alarma` | Una fila por señal. |
| `.especialidades[]` | `dominio_especialidad` | `orden` por posición; `nombre_normalizado`. |
| `.pruebas[]` | `dominio_prueba` | `nombre` y `orden`. |
| `.posibles_asociaciones[]` | `dominio_asociacion` | `valor`. |
| `.a_descartar[]` | `dominio_descartar` | `valor`. |
| `.preguntas[]` | `dominio_pregunta` | `id` → `clave`; `texto` → `texto`. |
| `aprendido.json[clave].ejemplos[]` | `dominio_ejemplo` | `origen = 'aprendido'` o `seed`. |
| `aprendido.json[clave].palabras_clave[]` | `dominio_palabra_clave` | `origen = 'aprendido'`. |
| Catálogo PHP `/Api/apiEspecialidades` | Sin tabla persistida | Se cachea en memoria (`tools/php_client.py`, TTL 600 s). |

## 3.12 Estado actual observado de la KB curada

| Métrica | Valor del seed | Observación |
|---|---:|---|
| Dominios definidos | 4 | `dolor_toracico`, `fiebre`, `dolor_abdominal`, `lesion_piel`. |
| Preguntas curadas | 19 | 5 + 5 + 5 + 4. |
| Palabras clave curadas | 39 | 9 + 6 + 8 + 16. |
| Señales de alarma | 31 | 9 + 8 + 6 + 8. |
| Especialidades candidatas | 5 | Incluye `CONSULTA GENERAL` como respaldo. |
| Pruebas orientativas | 11 | 3 + 3 + 3 + 2. |
| Asociaciones posibles | 12 | 3 por dominio. |
| Hallazgos a descartar | 12 | 3 por dominio. |
| Ejemplos aprendidos | 4 | 3 de dolor torácico y 1 de lesión en la piel. |
| Palabras aprendidas | 0 | El archivo existe, pero no tiene palabras manuales. |

> Estas cifras son las del **seed** `knowledge/dominios.json` y `knowledge/aprendido.json`. La KB runtime puede incluir dominios aprendidos y propuestas aprobadas; para medirla usa `GET /conocimiento`, `GET /dominios/aprendidos` o una consulta directa a `storage/midi.db`.

## 3.13 Reglas de integridad y validación

| ID | Regla | Dónde se aplica |
|---|---|---|
| **RI-01** | Todo dominio debe tener `clave` única y `nombre` no vacío. | `dominio.clave` UNIQUE; `dominio()` |
| **RI-02** | `min_preguntas ≥ 1` y `max_preguntas ≥ min_preguntas`. | Revisión de KB y valores de seed; el esquema no impone `CHECK` compuesto. |
| **RI-03** | Cada pregunta debe tener `clave` única dentro del dominio y texto no vacío. | `UNIQUE (dominio_id, clave)`, `proxima_pregunta` |
| **RI-04** | La especialidad candidata debe existir en el catálogo real; si no, el modelo degrada a `catalogo`. | `especialidad_candidata`, `validar_respuesta` |
| **RI-05** | Si no hay especialidad candidata, se usa `CONSULTA GENERAL` como respaldo. | `especialidad_candidata` |
| **RI-06** | Una señal de alarma detectada cierra el cuestionario y produce `emergencia`. | `hay_alarma` |
| **RI-07** | Los ejemplos aprendidos se normalizan y no se duplican. | `UNIQUE (dominio_id, texto_normalizado)` |
| **RI-08** | `estado_json`, `datos_json`, `embedding`, `pruebas_sugeridas` y `json_respuesta` deben ser JSON válido. | Serialización / lectura |
| **RI-09** | `mensajes.rol` solo admite `user` o `model`. | `agregar_mensaje` |
| **RI-10** | La memoria es única por `(id_usuario, id_paciente)`. | `UNIQUE` en SQLite |
| **RI-11** | La auditoría es append-only: no se actualiza ni se borra desde la API. | `storage/auditoria.py` |
| **RI-12** | Al borrar una sesión se borran sus mensajes; `consulta.session_id` queda en NULL y la auditoría se conserva. | `borrar_sesion` |
| **RI-13** | El borrado de memoria puede ser por paciente o por todo el usuario. | `DELETE /memoria` |
| **RI-14** | Un dominio aprendido debe poder revertirse sin borrar conocimiento. | `dominios_aprendidos.revertir` |

## 3.14 Ciclo de vida de los datos

| Dato | Creación | Actualización | Borrado | Retención recomendada |
|---|---|---|---|---|
| Sesión | Primer `POST /orientar` con `session_id` nuevo. | Cada turno actualiza `estado_json` y `actualizada_en`. | `DELETE /sesiones/{id}`. | Según política de la clínica; sugerido 90 días. |
| Mensajes | Cada turno agrega un mensaje `user` y uno `model`. | No se actualizan. | En cascada al borrar la sesión. | Igual que la sesión. |
| Consulta / turno | Cada petición crea o reutiliza una consulta y un turno. | Se actualizan tipo, origen, degradado y cierre. | La consulta queda con `session_id = NULL`; el turno se conserva. | Igual que la evidencia. |
| Evidencia | Al cerrar el turno. | No se actualiza. | Con la consulta/turno. | 1 año desde el cierre del caso. |
| Validación / propuestas | Si la confianza o la muestra dorada lo requieren. | Lease, decisión y aprobación. | No se borran; se marcan como resueltas. | 1 año. |
| Memoria | Al cargar controles/patologías. | `UPSERT` por usuario/paciente; embedding en segundo plano. | `DELETE /memoria` por paciente o usuario. | Mientras exista relación con el paciente. |
| Auditoría | Cada consulta. | No se actualiza. | No hay borrado por API. | Sugerido 1 año. |
| KB curada | Seed desde JSON o edición de tablas. | Propuestas aprobadas o migración. | Borrado lógico (`activo = 0`). | Permanente, versionada. |
| Dominio aprendido | Cierre del flujo general con filtros. | `publicar` / `revertir`. | Desactivación lógica. | Permanente, auditable. |
| Catálogo | `GET /Api/apiEspecialidades`. | TTL de 600 s en memoria. | Se descarta al reiniciar. | No persistente. |

## 3.15 Consultas de apoyo para la presentación

```sql
-- 1. Cobertura de la base de conocimiento por dominio
SELECT d.clave,
       d.nombre,
       COUNT(DISTINCT p.id) AS preguntas,
       COUNT(DISTINCT s.id) AS senales_alarma
FROM dominio d
LEFT JOIN dominio_pregunta p      ON p.dominio_id = d.id AND p.activo = 1
LEFT JOIN dominio_senal_alarma s  ON s.dominio_id = d.id AND s.activo = 1
GROUP BY d.clave, d.nombre
ORDER BY preguntas DESC;

-- 2. Uso real por dominio y latencia promedio
SELECT dominio,
       COUNT(*)                   AS consultas,
       ROUND(AVG(latencia_ms), 1) AS latencia_promedio_ms
FROM auditoria
WHERE dominio IS NOT NULL
GROUP BY dominio
ORDER BY consultas DESC;

-- 3. Memorias pendientes de embedding
SELECT id_usuario, id_paciente, actualizada_en
FROM memorias
WHERE embedding IS NULL;

-- 4. Ejemplos por dominio
SELECT d.clave, COUNT(*) AS ejemplos
FROM dominio_ejemplo e
JOIN dominio d ON d.id = e.dominio_id
WHERE e.activo = 1 AND e.estado = 'aprobado'
GROUP BY d.clave
ORDER BY ejemplos DESC;
```

## 3.16 Seguridad y privacidad de la base de conocimiento

| Riesgo | Control actual | Recomendación |
|---|---|---|
| Acceso no autorizado a auditoría | `X-API-Key` en `GET /auditoria`. | Añadir validación de rol y registro de quién consulta la auditoría. |
| Datos clínicos en texto plano | SQLite local. | Cifrado en reposo y permisos de archivo restringidos. |
| Embeddings considerados dato sensible | Se almacenan como JSON. | Tratarlos como dato clínico y aplicar la misma retención. |
| Fuga de datos en logs | Se registra longitud y hash de la consulta, no el texto crudo; `auditoria.consulta` sí conserva el texto completo en SQLite. | Revisar política de logs y acceso a la base. |
| Borrado incompleto | Se borra sesión/mensajes/memoria, no auditoría ni evidencia. | Definir política de retención y borrado auditado. |
| KB aprendida sin revisión | El dominio automático pasa filtros y se publica; las frases manuales van a propuestas. | Revisar dominio aprendido y usar `POST /dominios/{clave}/revertir` si corresponde. |

## 3.17 Guion breve para la diapositiva

> «La base de conocimiento tiene dos planos. El primero es el conocimiento curado y aprendido: un dominio concentra sus preguntas, señales de alarma, especialidades, pruebas, asociaciones y ejemplos. Ese plano ya vive en SQLite, con versiones (`kb_version`) y alias; los JSON son solo la semilla de migración. El segundo es el conocimiento operativo: sesiones, mensajes, consultas, turnos, evidencia, validación, propuestas, memoria y auditoría. La relación entre ambos es lógica: el dominio se referencia desde `consulta` y `auditoria`; la especialidad sugerida se valida contra el catálogo real; y cada orientación queda trazada. Así se garantiza que MIDI no invente especialidades y que toda corrección sea auditable.»

## 3.18 Apéndice: fuente PlantUML del modelo curado

> **Nota de layout:** el modelo se separó en tres vistas para evitar cruces: vocabulario, salidas clínicas y versiones de KB. `dominio` se repite en las dos primeras porque es el centro del modelo; así cada diagrama queda limpio. Se usa `linetype polyline`, `left to right direction` y `layout smetana`.

### 3.18.1 Dominio y vocabulario

```plantuml
@startuml Modelo_KB_Vocabulario
!pragma layout smetana
scale max 1920 width
skinparam shadowing false
skinparam defaultFontName Arial
hide circle
skinparam linetype polyline
skinparam nodesep 35
skinparam ranksep 55
left to right direction

entity "dominio" as DOMINIO {
  * id : INTEGER <<PK>>
  --
  clave : TEXT <<UK>>
  nombre : TEXT
  min_preguntas : INTEGER
  max_preguntas : INTEGER
  activo : INTEGER
  origen : TEXT
  confianza : REAL
  creado_en : TEXT
  actualizado_en : TEXT
}

entity "dominio_palabra_clave" as PALABRA {
  * id : INTEGER <<PK>>
  --
  dominio_id : INTEGER <<FK>>
  valor : TEXT
  valor_normalizado : TEXT
  origen : TEXT
  activo : INTEGER
  estado : TEXT
  alias_de : INTEGER
  creado_en : TEXT
}

entity "dominio_senal_alarma" as SENAL {
  * id : INTEGER <<PK>>
  --
  dominio_id : INTEGER <<FK>>
  valor : TEXT
  valor_normalizado : TEXT
  origen : TEXT
  activo : INTEGER
  estado : TEXT
  alias_de : INTEGER
  creado_en : TEXT
}

entity "dominio_pregunta" as PREGUNTA {
  * id : INTEGER <<PK>>
  --
  dominio_id : INTEGER <<FK>>
  clave : TEXT
  texto : TEXT
  orden : INTEGER
  activo : INTEGER
  estado : TEXT
  creado_en : TEXT
}

entity "dominio_especialidad" as DOMESP {
  * id : INTEGER <<PK>>
  --
  dominio_id : INTEGER <<FK>>
  nombre : TEXT
  nombre_normalizado : TEXT
  orden : INTEGER
  activo : INTEGER
  estado : TEXT
  creado_en : TEXT
}

DOMINIO ||--o{ PALABRA
DOMINIO ||--o{ SENAL
DOMINIO ||--o{ PREGUNTA
DOMINIO ||--o{ DOMESP

@enduml
```

### 3.18.2 Dominio y salidas clínicas

```plantuml
@startuml Modelo_KB_Salidas
!pragma layout smetana
scale max 1920 width
skinparam shadowing false
skinparam defaultFontName Arial
hide circle
skinparam linetype polyline
skinparam nodesep 35
skinparam ranksep 55
left to right direction

entity "dominio" as DOMINIO {
  * id : INTEGER <<PK>>
  --
  clave : TEXT <<UK>>
  nombre : TEXT
  min_preguntas : INTEGER
  max_preguntas : INTEGER
  activo : INTEGER
  origen : TEXT
  confianza : REAL
  creado_en : TEXT
  actualizado_en : TEXT
}

entity "dominio_prueba" as PRUEBA {
  * id : INTEGER <<PK>>
  --
  dominio_id : INTEGER <<FK>>
  nombre : TEXT
  nombre_normalizado : TEXT
  orden : INTEGER
  activo : INTEGER
  estado : TEXT
  creado_en : TEXT
}

entity "dominio_asociacion" as ASOC {
  * id : INTEGER <<PK>>
  --
  dominio_id : INTEGER <<FK>>
  valor : TEXT
  valor_normalizado : TEXT
  orden : INTEGER
  activo : INTEGER
  estado : TEXT
  creado_en : TEXT
}

entity "dominio_descartar" as DESC {
  * id : INTEGER <<PK>>
  --
  dominio_id : INTEGER <<FK>>
  valor : TEXT
  valor_normalizado : TEXT
  orden : INTEGER
  activo : INTEGER
  estado : TEXT
  creado_en : TEXT
}

entity "dominio_ejemplo" as EJEMPLO {
  * id : INTEGER <<PK>>
  --
  dominio_id : INTEGER <<FK>>
  texto : TEXT
  texto_normalizado : TEXT
  origen : TEXT
  creado_por : TEXT
  activo : INTEGER
  estado : TEXT
  creado_en : TEXT
}

DOMINIO ||--o{ PRUEBA
DOMINIO ||--o{ ASOC
DOMINIO ||--o{ DESC
DOMINIO ||--o{ EJEMPLO

@enduml
```

### 3.18.3 Versiones de la KB

```plantuml
@startuml Modelo_KB_Versiones
!pragma layout smetana
scale max 1920 width
skinparam shadowing false
skinparam defaultFontName Arial
hide circle
skinparam linetype polyline
left to right direction

entity "kb_version" as KBV {
  * id : INTEGER <<PK>>
  --
  descripcion : TEXT
  autor : TEXT
  hash : TEXT <<UK>>
  normalizer_version : TEXT
  snapshot_json : TEXT
  creada_en : TEXT
  activa : INTEGER
}

entity "kb_version_item" as KBVI {
  * id : INTEGER <<PK>>
  --
  kb_version_id : INTEGER <<FK>>
  tipo : TEXT
  elemento_id : INTEGER
  dominio_id : INTEGER
  clave : TEXT
  valor : TEXT
  valor_normalizado : TEXT
  estado : TEXT
  alias_de : INTEGER
}

KBV ||--o{ KBVI

@enduml
```

## 3.19 Zoom ER: tablas de aprendizaje

Este zoom muestra solo las tablas que intervienen cuando MIDI aprende un dominio nuevo. La definición del dominio sigue en `dominio` y sus tablas hijas; `dominio_aprendido` guarda la procedencia, no una copia JSON.

```mermaid
erDiagram
    DOMINIO ||--o| DOMINIO_APRENDIDO : "audita"
    CONSULTA ||--o{ DOMINIO_APRENDIDO : "origen"
    EVIDENCIA_TURNO ||--o{ DOMINIO_APRENDIDO : "evidencia"

    DOMINIO {
        int id PK
        string clave UK
        string nombre
        string origen
        real confianza
        int activo
    }
    DOMINIO_APRENDIDO {
        int id PK
        int dominio_id FK
        int consulta_id FK
        int evidencia_turno_id FK
        string motivo
        string especialidad
        real confianza
        string estado
        string creada_en
        string revertido_en
        string revertido_por
    }
    CONFIG_APRENDIZAJE {
        string clave PK
        string valor
        string actualizado_en
    }
    KB_VERSION {
        int id PK
        string descripcion
        string autor
        string hash UK
        string normalizer_version
        string snapshot_json
        string creada_en
        int activa
    }
```

### Ciclo de vida del dominio

```mermaid
stateDiagram-v2
    [*] --> Semilla: seed_kb
    [*] --> Aprendido: dominio_aprendido
    Semilla --> Activo: publicar_version
    Aprendido --> Activo: publicar_version
    Activo --> Activo: nueva kb_version
    Activo --> Revertido: POST /dominios/{clave}/revertir
    Revertido --> [*]
```

**Reglas:**

- `dominio.origen` distingue `seed` de `aprendido`; `dominio.activo` es el borrado lógico.
- `dominio_aprendido.estado` solo admite `activo` o `revertido`; no hay aprobación manual.
- `config_aprendizaje` guarda `activo`, `min_preguntas`, `similitud_duplicado` y `max_por_conversacion`.
- Revertir no borra filas: desactiva el dominio, marca la auditoría y publica una nueva `kb_version`.
- La definición completa del dominio vive en `dominio`, `dominio_pregunta`, `dominio_palabra_clave`, `dominio_senal_alarma`, `dominio_especialidad`, `dominio_prueba`, `dominio_asociacion`, `dominio_descartar` y `dominio_ejemplo`.
