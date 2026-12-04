---
title: "Diagrama general de casos de uso del sistema"
subtitle: "Sistema CEM Jehová Rafa · Componente inteligente MIDI"
version: "2.0"
date: "2026-12-03"
---

# 1. Diagrama general de casos de uso del sistema

## 1.1 Ficha del diagrama

| Elemento | Detalle |
|---|---|
| **Nombre** | Diagrama general de casos de uso del sistema CEM Jehová Rafa con énfasis en MIDI |
| **Tipo** | Diagrama UML de casos de uso (vista de contexto) |
| **Propósito** | Identificar actores, servicios del sistema y el lugar que ocupa el componente inteligente dentro de la operación de la clínica |
| **Alcance** | Sistema web CEM Jehová Rafa + componente inteligente MIDI |
| **Nivel** | Contexto general / caja negra |
| **Actores** | Usuario, Sistema PHP CEMJR, MIDI |
| **Fuente** | `main.py`, `guia.md`, `ai/`, `tools/`, `config/modulos.py`, `EGM.md` |

> **Decisión de modelado:** el proveedor de IA y SQLite **no son actores**. El proveedor es un componente interno de MIDI (C-08) y SQLite es su persistencia (C-05/C-06). El paciente tampoco es actor: el personal lo registra y consulta.

## 1.2 Diagrama general

> **Lectura:** el rectángulo gris es el sistema CEM. El bloque central es MIDI. El usuario entra por el sistema PHP; PHP actúa como proxy y fuente de datos; MIDI ejecuta los casos internos y las escrituras en su base local. Las relaciones `<<include>>` y `<<extend>>` muestran dependencias; la persistencia se agrupa en tres casos para no llenar el diagrama de tablas.

```mermaid
flowchart LR
    USR(["Usuario"])
    PHP(["Sistema PHP CEMJR"])
    MIDI(["MIDI"])

    subgraph SIS["Sistema CEM Jehová Rafa"]
        direction TB

        subgraph HUM["Casos del usuario"]
            direction TB
            CU01["CU-01<br/>Iniciar sesión"]
            CU02["CU-02<br/>Orientar consulta"]
            CU03["CU-03<br/>Consultar catálogo<br/>y directorio"]
            CU04["CU-04<br/>Consultar dominios<br/>disponibles"]
            CU05["CU-05<br/>Navegar a módulos"]
            CU06["CU-06<br/>Preparar registro<br/>de paciente"]
            CU07["CU-07<br/>Auditar consultas"]
            CU08["CU-08<br/>Administrar<br/>conocimiento"]
            CU09["CU-09<br/>Gestionar memoria"]
            CU10["CU-10<br/>Validar casos"]
            CU11["CU-11<br/>Revertir dominio<br/>aprendido"]
        end

        subgraph NUC["Núcleo MIDI"]
            direction TB
            CU12["CU-12<br/>Detectar dominio"]
            CU13["CU-13<br/>Aplicar cuestionario<br/>guiado"]
            CU14["CU-14<br/>Evaluar señales<br/>de alarma"]
            CU15["CU-15<br/>Identificar paciente<br/>y antecedentes"]
            CU16["CU-16<br/>Recuperar memoria"]
            CU17["CU-17<br/>Redactar orientación"]
            CU18["CU-18<br/>Sugerir especialidad<br/>y pruebas"]
            CU19["CU-19<br/>Ofrecer acción de cita"]
            CU20["CU-20<br/>Aprender dominio"]
        end

        subgraph PER["Persistencia en SQLite"]
            direction TB
            CU21["CU-21<br/>Guardar en KB<br/>y publicar versión"]
            CU22["CU-22<br/>Guardar turno<br/>sesión · evidencia<br/>auditoría · validación"]
            CU23["CU-23<br/>Guardar memoria"]
        end
    end

    USR --> CU01
    USR --> CU02
    USR --> CU03
    USR --> CU04
    USR --> CU05
    USR --> CU06
    USR --> CU07
    USR --> CU08
    USR --> CU09
    USR --> CU10
    USR --> CU11

    PHP --> CU01
    PHP --> CU02
    PHP --> CU03
    PHP --> CU06
    PHP --> CU07
    PHP --> CU10

    MIDI --> CU12
    MIDI --> CU13
    MIDI --> CU14
    MIDI --> CU15
    MIDI --> CU16
    MIDI --> CU17
    MIDI --> CU18
    MIDI --> CU19
    MIDI --> CU20
    MIDI --> CU21
    MIDI --> CU22
    MIDI --> CU23

    CU02 -.->|"<<include>>"| CU12
    CU02 -.->|"<<include>>"| CU13
    CU02 -.->|"<<include>>"| CU17
    CU02 -.->|"<<include>>"| CU22
    CU13 -.->|"<<include>>"| CU14
    CU13 -.->|"<<extend>>"| CU15
    CU13 -.->|"<<extend>>"| CU16
    CU17 -.->|"<<include>>"| CU18
    CU18 -.->|"<<extend>>"| CU19
    CU20 -.->|"<<include>>"| CU21
    CU08 -.->|"<<include>>"| CU21
    CU11 -.->|"<<include>>"| CU21
    CU09 -.->|"<<include>>"| CU23

    classDef actor fill:#1f2937,color:#ffffff,stroke:#111827,stroke-width:2px
    classDef uc fill:#eef2ff,color:#1e1b4b,stroke:#4f46e5,stroke-width:1.5px
    classDef core fill:#e0e7ff,color:#1e1b4b,stroke:#4338ca,stroke-width:2px
    classDef per fill:#ecfdf5,color:#064e3b,stroke:#047857,stroke-width:1.5px
    classDef ext fill:#fff7ed,color:#7c2d12,stroke:#ea580c,stroke-width:1.5px

    class USR,PHP,MIDI actor
    class CU01,CU02,CU03,CU04,CU05,CU06,CU07,CU08,CU09,CU10,CU11 uc
    class CU12,CU13,CU14,CU15,CU16,CU17,CU18,CU19,CU20 core
    class CU21,CU22,CU23 per
```

## 1.3 Actores del sistema

| Actor | Tipo | Descripción | Interacción con MIDI |
|---|---|---|---|
| **Usuario** | Humano | Personal del centro: recepción, médico, administrador o superusuario. Los roles se explican aparte; no son actores distintos. | Envía consultas, usa el chat, consulta catálogo/dominios, prepara pacientes, audita, administra conocimiento y valida casos. |
| **Sistema PHP CEMJR** | Sistema | Sistema de gestión existente: autenticación, pacientes, citas, catálogo y datos clínicos. | Actúa como proxy del chat, entrega catálogo y datos de solo lectura, confirma el alta del paciente y aloja los módulos de auditoría/validación. |
| **MIDI** | Sistema | Componente inteligente de orientación clínica. | Detecta dominio, pregunta, evalúa alarmas, redacta, aprende y persiste en su base local. |

**No son actores:**

- Proveedor de IA: componente C-08, dependencia externa de MIDI.
- SQLite: persistencia C-05/C-06, interna a MIDI.
- Paciente: persona atendida; no interactúa directamente con el sistema.

## 1.4 Catálogo de casos de uso

### Casos del usuario

| ID | Caso de uso | Actor | Propósito | Relación | Evidencia |
|---|---|---|---|---|---|
| **CU-01** | Iniciar sesión | Usuario, PHP | Autenticarse en PHP y abrir el chat. | — | `ControllerChat`, sesión PHP |
| **CU-02** | Orientar consulta | Usuario, PHP, MIDI | Enviar el motivo y recibir una respuesta estructurada. | Incluye CU-12, CU-13, CU-17 y CU-22 | `POST /orientar` |
| **CU-03** | Consultar catálogo y directorio | Usuario, PHP, MIDI | Ver especialidades y doctores. | — | `ControllerApi`, `listar_doctores` |
| **CU-04** | Consultar dominios disponibles | Usuario, MIDI | Listar los dominios clínicos activos de la KB. | — | `_respuesta_dominios`, `GET /dominios/aprendidos` |
| **CU-05** | Navegar a módulos | Usuario, PHP | Abrir un módulo del sistema. | — | `RUTAS_FRONTEND` |
| **CU-06** | Preparar registro de paciente | Usuario, PHP, MIDI | Recoger datos y devolver un borrador; PHP confirma el alta. | — | `paciente_borrador`, `guardarDesdeChatbot` |
| **CU-07** | Auditar consultas | Usuario, MIDI | Consultar el registro append-only. | — | `GET /auditoria` |
| **CU-08** | Administrar conocimiento | Usuario, MIDI | Proponer, aprobar o rechazar conocimiento. | Incluye CU-21 | `GET/POST /conocimiento`, `/propuestas` |
| **CU-09** | Gestionar memoria | Usuario, MIDI | Consultar o borrar memoria. | Incluye CU-23 | `GET /memoria/similares`, `DELETE /memoria` |
| **CU-10** | Validar casos | Usuario, PHP, MIDI | Revisar la cola de validación y decidir. | Incluye CU-22 | `/validaciones` |
| **CU-11** | Revertir dominio aprendido | Usuario, MIDI | Desactivar un dominio automático y republicar la KB. | Incluye CU-21 | `POST /dominios/{clave}/revertir` |

### Núcleo MIDI

| ID | Caso de uso | Propósito | Relación | Evidencia |
|---|---|---|---|---|
| **CU-12** | Detectar dominio clínico | Clasificar la consulta en un dominio o «sin dominio». | `<<include>>` de CU-02 | `detectar_dominio`, `detectar_candidatos` |
| **CU-13** | Aplicar cuestionario guiado | Hacer de 3 a 5 preguntas y decidir el cierre. | `<<include>>` de CU-02 | `_flujo_cuestionario` |
| **CU-14** | Evaluar señales de alarma | Interrumpir y derivar a emergencia. | `<<include>>` de CU-13 | `hay_alarma` |
| **CU-15** | Identificar paciente y antecedentes | Resolver cédula y leer controles/patologías. | `<<extend>>` de CU-13 | `_resolver_paciente`, `_cargar_contexto` |
| **CU-16** | Recuperar memoria | Reutilizar el resumen por usuario/paciente. | `<<extend>>` de CU-13 | `storage/memoria.py` |
| **CU-17** | Redactar orientación | Generar el mensaje final no diagnóstico. | `<<include>>` de CU-02 | `proveedor.orientar` |
| **CU-18** | Sugerir especialidad y pruebas | Asociar el caso al catálogo real. | `<<include>>` de CU-17 | `especialidad_candidata` |
| **CU-19** | Ofrecer acción de cita | Devolver el botón directo a `/Citas/citas`. | `<<extend>>` de CU-18 | `_accion`, `ruta_citas` |
| **CU-20** | Aprender dominio | Crear un dominio desde una entrevista general. | `<<include>>` de CU-21 | `ai/dominios.py` |

### Persistencia en SQLite

| ID | Caso de uso | Qué guarda | Evidencia |
|---|---|---|---|
| **CU-21** | Guardar en KB y publicar versión | Dominio, preguntas, palabras, señales, especialidades, pruebas, asociaciones, descartes, ejemplos, `kb_version` | `storage/dominios_aprendidos.py`, `conocimiento.publicar_version` |
| **CU-22** | Guardar turno | Sesión/estado, mensaje, evidencia, validación y auditoría/outbox en una sola transacción | `unidad_de_trabajo`, `sesiones`, `evidencia`, `auditoria` |
| **CU-23** | Guardar memoria | Resumen, datos y embedding | `storage/memoria.py` |

> **Agrupación:** las escrituras que ocurren juntas se modelan como un solo caso. `CU-22` cubre sesión, mensaje, evidencia, validación y auditoría porque se confirman en la misma unidad de trabajo. `CU-21` cubre la KB y su publicación porque la versión se crea al guardar.

## 1.5 Caso de uso central: CU-02 «Orientar consulta»

### 1.5.1 Identificación

| Campo | Valor |
|---|---|
| **Caso de uso** | CU-02 — Orientar consulta |
| **Actores** | Usuario (primario), Sistema PHP (secundario), MIDI (sistema) |
| **Precondición** | Sesión activa en PHP; `X-API-Key` válida; headers `X-Usuario-Id`, `X-Usuario-Rol` y `X-Usuario-Nombre`. |
| **Postcondición** | JSON `RespuestaOrientacion`; sesión, mensaje, consulta/turno, evidencia, validación (si aplica) y auditoría persistidos. |
| **Frecuencia** | Alta; flujo principal. |

### 1.5.2 Flujo principal

1. El usuario escribe el motivo en el chat de PHP.
2. `ControllerChat` agrega API key, headers y `peticion_id` (UUID v4), y llama a `POST /orientar`.
3. FastAPI valida la API key, recupera sesión e historial y aplica `guard.detectar_ataque`.
4. `alcance.clasificar` y `guard.detectar_benigno` descartan saludos, temas benignos y ataques.
5. MIDI detecta el dominio con la KB SQLite (palabras clave, alias y ejemplos).
6. Si hay dominio, aplica el cuestionario; evalúa alarmas antes de identificar al paciente.
7. Si no hay dominio, usa el flujo general con el LLM (máximo 5 preguntas o cierre explícito).
8. Al cerrar, construye la ficha clínica y pide la orientación al proveedor.
9. `validar_respuesta` corrige el JSON contra el esquema y el catálogo real.
10. MIDI agrega la acción (`Agendar cita` → `/Citas/citas`) y persiste el turno completo en una unidad de trabajo.
11. El relay mueve la auditoría del outbox a `auditoria`.
12. El navegador pinta la respuesta; si aplica, muestra el botón.

> **Seguridad:** antes del flujo, `guard.detectar_ataque` bloquea ataques; al final, `guard.sanitizar_respuesta` sanea la salida. Un ataque devuelve `fuera_de_alcance`; un tema benigno devuelve `aclaracion`.

### 1.5.3 Flujos alternativos

| Escenario | Comportamiento |
|---|---|
| **Sin dominio conocido** | Flujo general con LLM; hasta 5 preguntas o cierre explícito («finalizaron las preguntas», «ya terminé»). |
| **Cierre temprano** | Si el modelo concluye antes y el motivo es clínico, se pide el bloque `dominio_aprendido` con preguntas y se evalúa el aprendizaje. |
| **Paciente no encontrado** | Se pregunta la cédula una vez; si no se obtiene, se continúa sin historial. |
| **Emergencia** | Responde `emergencia` de inmediato, sin más preguntas. |
| **Especialidad inexistente** | Se degrada a `catalogo` con las especialidades reales. |
| **Fallo del proveedor** | Cadena de respaldo; si el JSON viene vacío o inválido, se reintenta y se prueba el siguiente modelo/proveedor. |
| **Catálogo no disponible** | El prompt indica «catálogo no disponible»; no se inventan especialidades. |
| **Sesión completada** | El siguiente mensaje inicia una nueva consulta. |
| **Consulta de dominios** | `CU-04` responde con la lista activa de la KB, sin llamar al LLM. |

### 1.5.4 Excepciones

| Excepción | Respuesta |
|---|---|
| API key ausente o inválida | `401` — «API key inválida». |
| Servicio sin configurar | `503` — «Servicio no configurado». |
| Error no controlado | Se registra y se devuelve `derivar` con mensaje de reintento. |
| JSON no parseable | Reintento correctivo; si persiste, `derivar`. |
| Fallo al guardar el turno | Se revierte la unidad de trabajo y se devuelve `503` reintentable con el mismo `peticion_id`. |

## 1.6 Matriz de trazabilidad actor — caso de uso

| Caso de uso | Usuario | Sistema PHP | MIDI |
|---|:---:|:---:|:---:|
| CU-01 Iniciar sesión | ● | ● | |
| CU-02 Orientar consulta | ● | ● | ● |
| CU-03 Catálogo y directorio | ● | ● | ● |
| CU-04 Dominios disponibles | ● | | ● |
| CU-05 Navegar a módulos | ● | ● | |
| CU-06 Preparar registro | ● | ● | ● |
| CU-07 Auditar consultas | ● | | ● |
| CU-08 Administrar conocimiento | ● | | ● |
| CU-09 Gestionar memoria | ● | | ● |
| CU-10 Validar casos | ● | ● | ● |
| CU-11 Revertir dominio | ● | | ● |
| CU-12 Detectar dominio | | | ● |
| CU-13 Cuestionario guiado | | | ● |
| CU-14 Señales de alarma | | | ● |
| CU-15 Paciente y antecedentes | | | ● |
| CU-16 Recuperar memoria | | | ● |
| CU-17 Redactar orientación | | | ● |
| CU-18 Especialidad y pruebas | | | ● |
| CU-19 Acción de cita | | | ● |
| CU-20 Aprender dominio | | | ● |
| CU-21 Guardar en KB | | | ● |
| CU-22 Guardar turno | | | ● |
| CU-23 Guardar memoria | | | ● |

**Leyenda:** ● = participa directamente.

## 1.7 Requisitos funcionales que soporta el diagrama

| ID | Requisito | Casos de uso |
|---|---|---|
| **RF-01** | Autenticar e identificar al usuario. | CU-01, CU-02 |
| **RF-02** | Recibir una consulta y devolver una respuesta estructurada. | CU-02, CU-17 |
| **RF-03** | Clasificar la consulta en un dominio conocido. | CU-12 |
| **RF-04** | Aplicar un cuestionario guiado y recordar respuestas. | CU-13 |
| **RF-05** | Detectar señales de alarma y derivar a emergencia. | CU-14 |
| **RF-06** | Recuperar antecedentes clínicos de solo lectura. | CU-15 |
| **RF-07** | Sugerir una especialidad existente y pruebas orientativas. | CU-18 |
| **RF-08** | Ofrecer una acción de navegación o cita. | CU-19, CU-05 |
| **RF-09** | Registrar cada consulta para auditoría y trazabilidad. | CU-22, CU-07 |
| **RF-10** | Aprender dominios y conocimiento nuevo. | CU-20, CU-21, CU-08 |
| **RF-11** | Gestionar la memoria por usuario y paciente. | CU-16, CU-23, CU-09 |
| **RF-12** | Devolver un borrador de paciente sin escribir en la base clínica. | CU-06 |
| **RF-13** | Listar los dominios clínicos disponibles. | CU-04 |
| **RF-14** | Validar casos y revertir dominios aprendidos. | CU-10, CU-11 |
| **RF-15** | Guardar la KB y publicar una versión trazable. | CU-21 |

## 1.8 Alcance y límites

| Dentro del alcance | Fuera del alcance |
|---|---|
| Orientación hacia una especialidad del catálogo. | Diagnóstico definitivo o prescripción. |
| Cuestionario guiado de 3 a 5 preguntas. | Tratamiento, dosis o cuidados en casa. |
| Lectura de antecedentes por HTTP. | Escritura directa en MariaDB o alta clínica desde FastAPI. |
| Borrador de paciente para confirmación en PHP. | Alta definitiva del paciente desde MIDI. |
| Botón directo al módulo de citas (`/Citas/citas`). | Reserva o validación de disponibilidad dentro del chat. |
| Auditoría, evidencia y memoria en SQLite. | SQLite como base clínica o fuente de verdad del paciente. |
| Aprendizaje automático de dominios con filtros y reversión. | Entrenamiento de un modelo con datos de pacientes. |
| Cadena de respaldo entre proveedores. | Disponibilidad absoluta de un proveedor externo. |

## 1.9 Guion breve para la diapositiva

> «El diagrama tiene tres actores: el usuario, el sistema PHP y MIDI. El usuario entra por PHP; PHP autentica, presta datos y confirma el alta del paciente; MIDI detecta el dominio, pregunta, evalúa alarmas, redacta y aprende. Las escrituras en SQLite se modelan como casos: guardar en KB, guardar turno y guardar memoria. El proveedor de IA y SQLite no son actores: son componentes internos. La decisión clínica final queda en el médico.»

## 1.10 Diagramas por actor

### 1.10.1 Actor Usuario

```mermaid
flowchart LR
    USR(["Usuario"])
    subgraph U["Casos del usuario"]
        direction TB
        CU01["CU-01<br/>Iniciar sesión"]
        CU02["CU-02<br/>Orientar consulta"]
        CU03["CU-03<br/>Consultar catálogo"]
        CU04["CU-04<br/>Consultar dominios"]
        CU05["CU-05<br/>Navegar a módulos"]
        CU06["CU-06<br/>Preparar registro"]
        CU07["CU-07<br/>Auditar consultas"]
        CU08["CU-08<br/>Administrar conocimiento"]
        CU09["CU-09<br/>Gestionar memoria"]
        CU10["CU-10<br/>Validar casos"]
        CU11["CU-11<br/>Revertir dominio"]
    end
    USR --> CU01
    USR --> CU02
    USR --> CU03
    USR --> CU04
    USR --> CU05
    USR --> CU06
    USR --> CU07
    USR --> CU08
    USR --> CU09
    USR --> CU10
    USR --> CU11
    classDef actor fill:#1f2937,color:#ffffff,stroke:#111827,stroke-width:2px
    classDef uc fill:#eef2ff,color:#1e1b4b,stroke:#4f46e5,stroke-width:1.5px
    class USR actor
    class CU01,CU02,CU03,CU04,CU05,CU06,CU07,CU08,CU09,CU10,CU11 uc
```

### 1.10.2 Actor Sistema PHP

```mermaid
flowchart LR
    PHP(["Sistema PHP CEMJR"])
    subgraph P["Servicios que presta PHP"]
        direction TB
        CU01["CU-01<br/>Iniciar sesión"]
        CU02["CU-02<br/>Orientar consulta<br/>(proxy)"]
        CU03["CU-03<br/>Catálogo y directorio"]
        CU06["CU-06<br/>Confirmar alta<br/>de paciente"]
        CU07["CU-07<br/>Módulo de auditoría"]
        CU10["CU-10<br/>Módulo de validación"]
    end
    PHP --> CU01
    PHP --> CU02
    PHP --> CU03
    PHP --> CU06
    PHP --> CU07
    PHP --> CU10
    classDef actor fill:#1f2937,color:#ffffff,stroke:#111827,stroke-width:2px
    classDef uc fill:#fff7ed,color:#7c2d12,stroke:#ea580c,stroke-width:1.5px
    class PHP actor
    class CU01,CU02,CU03,CU06,CU07,CU10 uc
```

### 1.10.3 Actor MIDI

```mermaid
flowchart LR
    MIDI(["MIDI"])
    subgraph N["Núcleo"]
        direction TB
        CU12["CU-12<br/>Detectar dominio"]
        CU13["CU-13<br/>Cuestionario guiado"]
        CU14["CU-14<br/>Señales de alarma"]
        CU15["CU-15<br/>Paciente y antecedentes"]
        CU16["CU-16<br/>Recuperar memoria"]
        CU17["CU-17<br/>Redactar orientación"]
        CU18["CU-18<br/>Sugerir especialidad"]
        CU19["CU-19<br/>Ofrecer acción de cita"]
        CU20["CU-20<br/>Aprender dominio"]
    end
    subgraph Q["Persistencia"]
        direction TB
        CU21["CU-21<br/>Guardar en KB<br/>y publicar versión"]
        CU22["CU-22<br/>Guardar turno"]
        CU23["CU-23<br/>Guardar memoria"]
    end
    MIDI --> CU12
    MIDI --> CU13
    MIDI --> CU14
    MIDI --> CU15
    MIDI --> CU16
    MIDI --> CU17
    MIDI --> CU18
    MIDI --> CU19
    MIDI --> CU20
    MIDI --> CU21
    MIDI --> CU22
    MIDI --> CU23
    CU13 -.->|include| CU14
    CU13 -.->|extend| CU15
    CU13 -.->|extend| CU16
    CU17 -.->|include| CU18
    CU18 -.->|extend| CU19
    CU20 -.->|include| CU21
    classDef actor fill:#1f2937,color:#ffffff,stroke:#111827,stroke-width:2px
    classDef core fill:#e0e7ff,color:#1e1b4b,stroke:#4338ca,stroke-width:2px
    classDef per fill:#ecfdf5,color:#064e3b,stroke:#047857,stroke-width:1.5px
    class MIDI actor
    class CU12,CU13,CU14,CU15,CU16,CU17,CU18,CU19,CU20 core
    class CU21,CU22,CU23 per
```

## 1.11 Apéndice: fuente PlantUML del diagrama general

```plantuml
@startuml Casos_Uso_General
left to right direction
skinparam packageStyle rectangle
skinparam actorStyle awesome
skinparam shadowing false
skinparam defaultFontName Arial
skinparam usecase {
  BackgroundColor #EEF2FF
  BorderColor #4F46E5
  FontColor #1E1B4B
}

actor "Usuario" as USR
actor "Sistema PHP CEMJR" as PHP
actor "MIDI" as MIDI

rectangle "Sistema CEM Jehová Rafa" {
  usecase "CU-01 Iniciar sesión" as CU01
  usecase "CU-02 Orientar consulta" as CU02
  usecase "CU-03 Catálogo y directorio" as CU03
  usecase "CU-04 Dominios disponibles" as CU04
  usecase "CU-05 Navegar a módulos" as CU05
  usecase "CU-06 Preparar registro" as CU06
  usecase "CU-07 Auditar consultas" as CU07
  usecase "CU-08 Administrar conocimiento" as CU08
  usecase "CU-09 Gestionar memoria" as CU09
  usecase "CU-10 Validar casos" as CU10
  usecase "CU-11 Revertir dominio" as CU11

  rectangle "Núcleo MIDI" {
    usecase "CU-12 Detectar dominio" as CU12
    usecase "CU-13 Cuestionario" as CU13
    usecase "CU-14 Señales de alarma" as CU14
    usecase "CU-15 Paciente y antecedentes" as CU15
    usecase "CU-16 Recuperar memoria" as CU16
    usecase "CU-17 Redactar orientación" as CU17
    usecase "CU-18 Especialidad y pruebas" as CU18
    usecase "CU-19 Acción de cita" as CU19
    usecase "CU-20 Aprender dominio" as CU20
  }

  rectangle "Persistencia SQLite" {
    usecase "CU-21 Guardar en KB" as CU21
    usecase "CU-22 Guardar turno" as CU22
    usecase "CU-23 Guardar memoria" as CU23
  }
}

USR --> CU01
USR --> CU02
USR --> CU03
USR --> CU04
USR --> CU05
USR --> CU06
USR --> CU07
USR --> CU08
USR --> CU09
USR --> CU10
USR --> CU11

PHP --> CU01
PHP --> CU02
PHP --> CU03
PHP --> CU06
PHP --> CU07
PHP --> CU10

MIDI --> CU12
MIDI --> CU13
MIDI --> CU14
MIDI --> CU15
MIDI --> CU16
MIDI --> CU17
MIDI --> CU18
MIDI --> CU19
MIDI --> CU20
MIDI --> CU21
MIDI --> CU22
MIDI --> CU23

CU02 ..> CU12 : <<include>>
CU02 ..> CU13 : <<include>>
CU02 ..> CU17 : <<include>>
CU02 ..> CU22 : <<include>>
CU13 ..> CU14 : <<include>>
CU13 ..> CU15 : <<extend>>
CU13 ..> CU16 : <<extend>>
CU17 ..> CU18 : <<include>>
CU18 ..> CU19 : <<extend>>
CU20 ..> CU21 : <<include>>
CU08 ..> CU21 : <<include>>
CU11 ..> CU21 : <<include>>
CU09 ..> CU23 : <<include>>

@enduml
```
