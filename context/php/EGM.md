# Contexto PHP de CEMJR (`context/php`)

## Overview

`context/php` es una **copia de referencia** de los controladores PHP del Sistema CEM Jehová Rafa que MIDI consume o con los que se integra. Copia sincronizada con el repositorio CEMJR el 2026-12-03. No es código que ejecute FastAPI: sirve para documentar el contrato HTTP, los headers y las rutas reales.

El flujo principal es:

1. `ControllerChat::preguntar()` recibe la consulta del modal, valida sesión y CSRF, y llama a `POST /orientar` de FastAPI.
2. `ControllerApi` expone consultas GET de solo lectura para especialidades, doctores, usuarios, pacientes, controles y patologías.
3. `ControllerRoles`, `ControllerUsuarios`, `ModeloPermisos` y `Rutas` documentan la administración de roles/permisos y el enrutamiento del sistema PHP.

## Interface

### `ControllerChat.php`

- `chat()`: redirige a `/Inicio/inicio` para los enlaces antiguos.
- `validarSesionYCsrf()`: exige `$_SESSION['id_usuario']` y token CSRF por `X-CSRF-Token` o `csrf_token`; responde `401`/`403`.
- `preguntar()`: valida la consulta (1–2000 caracteres), lee `IA_API_URL` y `API_KEY_IA`, arma el payload `{consulta, session_id, peticion_id}` con un UUID v4 y envía `X-API-Key`, `X-Usuario-Id`, `X-Usuario-Rol` y `X-Usuario-Nombre`. El `peticion_id` es la clave de idempotencia del turno.
- `enviarConsultaIA(url, payload, headers)`: POST con cURL o `file_get_contents`; timeout de 60 s y conexión de 5 s; devuelve `null` si hay error HTTP.
- `borrarMemoria()`: proxy `DELETE /memoria` con `X-API-Key` y `X-Usuario-Id`.

### `ControllerApi.php`

- `validarApiKeyCompartida()`: compara `X-API-Key` con `API_KEY_IA` usando `hash_equals`.
- `apiEspecialidades()`: GET de categorías/especialidades activas.
- `apiDoctoresPorEspecialidad($datos)`: doctores de una categoría.
- `apiDatosUsuario($datos)`: datos clínicos del usuario/paciente asociado; devuelve `acceso: denegado` si no es personal del centro.
- `apiBuscarPaciente($datos)`: búsqueda por cédula/nombre/apellido; exige `X-Usuario-Id` y personal del centro.
- `apiControlesPaciente($datos)`: controles recientes; exige `X-Usuario-Id` y personal del centro.
- `apiPatologiasPaciente($datos)`: patologías; exige `X-Usuario-Id` y personal del centro.
- `validarPersonalDelCentroApi()`: valida `X-Usuario-Id` contra `ModeloApi::esPersonalDelCentro`.

### `ControllerPacientes.php`

- `guardarDesdeChatbot()`: confirma el borrador `paciente_borrador` con sesión y CSRF; crea el paciente desde el navegador, no desde FastAPI. Valida nacionalidad, cédula, nombre, apellido, teléfono, dirección, fecha de nacimiento y género, y audita el alta.

### `ControllerRoles.php`, `ControllerUsuarios.php`, `ModeloPermisos.php`, `Rutas.php`

- `ControllerRoles`: listado, alta, modificación, eliminación y permisos por rol/módulo.
- `ControllerUsuarios`: listado de usuarios/administradores, lista negra, alta/edición/baja y recuperación de contraseña.
- `ModeloPermisos`: lectura/escritura de módulos y permisos por rol.
- `Rutas`: constructor y `gestionarRutas()` para resolver la ruta solicitada.

## Invariants

- **API key compartida.** `API_KEY_IA` de PHP debe coincidir con `API_KEY_COMPARTIDA` de FastAPI.
- **Identidad firmada.** `ControllerChat` reenvía `X-Usuario-Id`, `X-Usuario-Rol`, `X-Usuario-Nombre`, `X-Usuario-Ts` y `X-Usuario-Firma` (HMAC-SHA256 de `id|rol|ts` con `IDENTITY_SECRET`). FastAPI verifica la firma; sin ella solo acepta mientras `REQUIERE_FIRMA_IDENTIDAD=false`.
- **Pacientes con identidad.** `apiBuscarPaciente`, `apiControlesPaciente` y `apiPatologiasPaciente` exigen `X-Usuario-Id` y que el usuario sea personal del centro.
- **Solo lectura.** Los endpoints de `ControllerApi` usados por MIDI son GET; no crean pacientes, citas ni facturas.
- **CSRF en el chat.** `ControllerChat` valida sesión y CSRF antes de llamar a FastAPI.
- **Idempotencia.** `ControllerChat` envía `peticion_id` (UUID v4); FastAPI reproduce la respuesta previa sin volver a llamar al LLM. Si falta, genera uno y registra una advertencia.
- **Alta de paciente con sesión.** `ControllerPacientes::guardarDesdeChatbot()` confirma el borrador con sesión y CSRF; `chatModal.js` lo invoca. FastAPI no escribe en la base clínica.

## Side Effects

- Llamada HTTP POST a `IA_API_URL` desde `ControllerChat`.
- Llamadas HTTP GET a `/Api/...` desde `ControllerApi`.
- Registro en `ModeloBitacora` al consultar el asistente (si falla, no interrumpe la respuesta).
- Sin escritura clínica desde MIDI.

## Verification

- Revisión estática de `ControllerChat.php` y `ControllerApi.php`.
- En el VPS: probar el flujo PHP → `/orientar` con una sesión real y verificar `X-API-Key`, `X-Usuario-Id`, `peticion_id` y CSRF.
- Verificar que `ControllerPacientes::guardarDesdeChatbot()` confirme el borrador con sesión y CSRF.
