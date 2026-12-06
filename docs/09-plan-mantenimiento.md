# Plan de mantenimiento del proyecto

* **Sistema:** Centro de Especialidades Médicas Jehová Rafa (Sistema CEM Jehová Rafa)
* **Fuente:** `PLAN DE MANTENIMIENTO DEL PROYECTO.docx` (documento consolidado)
* **Conversión a Markdown:** 2026-11-29
* **Contraste MIDI:** ver [`08-auditoria-mantenimiento.md`](./08-auditoria-mantenimiento.md)

> Documento convertido desde el `.docx` consolidado. Se conserva el contenido y se convirtieron las tablas a Markdown. Las secciones marcadas como `FALTA` se mantienen tal cual para no inventar información.

### Sistema de Gestión del Centro de Especialidades Médicas Jehová Rafa (SISTEMA CEM JEHOVÁ RAFA)

Según Kendall y Kendall (2003), el mantenimiento “es el proceso de modificar un sistema que está en uso; es la fase más costosa del proceso de desarrollo de sistemas” (p. 54). El costo no se mide únicamente en dinero: también comprende el tiempo, la energía y la coordinación que exige conservar la operatividad de una aplicación después de su entrega. En un sistema clínico, ese esfuerzo debe orientarse a proteger la continuidad del servicio, la integridad de los expedientes y la confidencialidad de los datos de los pacientes.

El Sistema de Gestión del Centro de Especialidades Médicas Jehová Rafa es una aplicación web desarrollada en PHP, JavaScript, HTML y CSS, con Apache como servidor y MySQL/MariaDB como motor de base de datos. Se organiza en dos esquemas: bd, para la información clínica, administrativa y de inventario, y segurity, para usuarios, roles, permisos y bitácora. La aplicación integra los módulos de inicio de sesión, pacientes, clientes, citas, control médico, hospitalización, insumos, entradas, facturación, proveedores, doctores, servicios, patologías, usuarios, roles, bitácora, reportes, estadísticas, perfil y mantenimiento. También dispone de endpoints para la aplicación móvil, un asistente de consulta con inteligencia artificial, un servicio WebSocket para citas próximas y un módulo de respaldo y restauración de las bases de datos.

Por tratarse de una solución que maneja información sensible, el mantenimiento no puede limitarse a corregir fallas cuando ya afectaron al usuario. Debe planificarse, documentarse y verificarse. Este plan toma como referencia la estructura del documento de mantenimiento del proyecto y la experiencia acumulada en el desarrollo, las migraciones, las pruebas automatizadas y la auditoría informática realizada al sistema.

## 5.1 Explicar el propósito del mantenimiento

Tener un objetivo claro en cualquier mantenimiento es fundamental para que se cumpla de manera eficiente y eficaz. Nava (2006) señala que entre los principales objetivos del mantenimiento se encuentran “evitar, contrarrestar, reducir o reparar las fallas” (p. 35). A partir de esa idea, el mantenimiento del sistema CEM Jehová Rafa persigue un conjunto de resultados concretos y verificables:
- Conservar la estabilidad del software, del servidor y de las bases de datos, de modo que los procesos clínicos y administrativos puedan ejecutarse sin interrupciones evitables.
- Prevenir la pérdida o la alteración de información mediante respaldos comprobados, restauraciones de prueba y controles de acceso.
- Corregir oportunamente los defectos confirmados, especialmente los que afectan la seguridad del paciente, la facturación, el inventario o la confidencialidad de los datos.
- Adaptar la aplicación a cambios de infraestructura, versiones de PHP, Apache, MySQL/MariaDB, dependencias de Composer, protocolos de red o servicios externos.
- Incorporar mejoras aprobadas por la clínica en los flujos de trabajo, la usabilidad, los reportes y el rendimiento, sin alterar reglas del negocio sin autorización.
- Mantener actualizada la documentación técnica y funcional, de manera que el sistema no dependa exclusivamente del equipo desarrollador inicial.
- Transferir conocimientos al personal de la clínica para que pueda operar el sistema, reconocer incidencias y escalarlas por el canal correspondiente.

El propósito final es entregar y sostener un sistema funcional, seguro y documentado, con estándares de calidad verificables y con capacidad de recuperación ante fallas. El mantenimiento abarca el software, la base de datos, la configuración del servidor, los respaldos, la documentación y la capacitación de los usuarios. No comprende, en cambio, la modificación unilateral de servicios de terceros ni la operación de la infraestructura externa que la clínica no controle.

### 5.1.1 Alcance y criterios de éxito

| Elemento | Alcance del mantenimiento | Criterio de éxito |
| --- | --- | --- |
| Aplicación web | Controladores, modelos, vistas, rutas, validaciones y recursos del frontend | Los módulos mantienen sus funciones y las pruebas de regresión no introducen fallas nuevas |
| Bases de datos | Esquemas bd y segurity, migraciones, vistas, procedimientos, índices y respaldos | La información se conserva íntegra y las migraciones se aplican en orden, con respaldo previo |
| Infraestructura | Apache, PHP, MySQL/MariaDB, HTTPS, permisos, variables de entorno y servicios auxiliares | El sistema permanece disponible y la configuración de producción es reproducible |
| Seguridad | Autenticación, sesiones, CSRF, permisos, hash de identificadores, cifrado y rate limiting | Los accesos no autorizados se bloquean y los incidentes quedan registrados |
| Documentación | Manuales, guías, migraciones, pruebas y este plan | La documentación refleja la versión desplegada y permite continuar el soporte |
| Personas | Usuarios, administradores y personal técnico designado | El personal opera sus funciones y reporta incidencias sin exponer datos clínicos |

## 5.2 Tipo de mantenimiento

Los tipos de mantenimiento varían según el entorno en que se apliquen. Para un sistema de información clínico se consideran el mantenimiento predictivo, el preventivo, el correctivo, el adaptativo y el perfectivo. En el proyecto se establecieron las siguientes modalidades:

Preventivo de corto y largo plazo. Comprende revisiones periódicas al software, a la base de datos y al servidor para evitar fallas de funcionalidad o de seguridad. El mantenimiento preventivo de corto plazo se ejecuta con frecuencia diaria, semanal o mensual y abarca la verificación de respaldos, la revisión de registros, el control de accesos y la ejecución de pruebas automatizadas. El de largo plazo se planifica por trimestre o semestre e incluye simulacros de restauración, revisión de dependencias, auditorías de permisos y actualizaciones de plataforma.

Correctivo de corto y largo plazo. Atiende fallas o errores generados por el software. La corrección de corto plazo se aplica ante incidentes que afectan la operación, como un error de acceso, un cálculo incorrecto en facturación o un registro que no se guarda. La corrección de largo plazo agrupa defectos de menor urgencia o cambios estructurales que requieren análisis, migración de datos y pruebas de regresión. En este proyecto, la auditoría informática y las pruebas de caja negra permitieron identificar hallazgos que se incorporaron al backlog de mantenimiento correctivo.

Adaptativo. Modifica el sistema para que siga funcionando cuando cambia su entorno. Incluye la actualización controlada de PHP, Apache, MySQL/MariaDB, Composer y las librerías del proyecto; la migración de rutas o dominios; la configuración de HTTPS y wss://; y la adecuación de la aplicación a las diferencias entre el ambiente local y el servidor VPS. Toda actualización debe probarse primero en un ambiente no productivo y debe contar con un plan de reversión.

Perfectivo. Incorpora mejoras solicitadas o detectadas durante la operación, tales como nuevos reportes, ajustes de usabilidad, optimización de consultas, mejoras en los formularios, ampliación de la aplicación móvil o nuevas funciones del asistente de consulta. La solicitud debe evaluarse, priorizarse y aprobarse antes de modificar reglas clínicas, administrativas o financieras.

Predictivo. Aunque el proyecto no dispone de sensores ni de un sistema formal de monitoreo predictivo, se aplica el principio de anticipación mediante el análisis de tendencias: crecimiento de la base de datos, aumento de registros en la bitácora, tiempos de respuesta, espacio en disco, errores repetidos en los registros del servidor y agotamiento de recursos del VPS. Estos indicadores permiten programar intervenciones antes de que se produzca una caída.

### Cuadro N.º 53. Tipos de mantenimiento aplicados al proyecto

| Tipo | Propósito | Ejemplos en el sistema | Periodicidad propuesta |
| --- | --- | --- | --- |
| Preventivo | Evitar fallas y pérdida de información | Verificar respaldos de bd y segurity, revisar bitácora y logs, validar permisos, ejecutar PHPUnit | Diaria, semanal, mensual y trimestral |
| Correctivo | Corregir defectos confirmados | Reparar cálculos de facturación, errores de inventario, fallas de acceso o de carga de imágenes | Según incidencia y prioridad |
| Adaptativo | Mantener compatibilidad con el entorno | Actualizar PHP, Apache, MariaDB y dependencias; ajustar rutas, HTTPS y WebSocket | Semestral o ante cambio de infraestructura |
| Perfectivo | Mejorar la solución | Nuevos reportes, optimización de consultas, mejoras de usabilidad y de la aplicación móvil | Según solicitud aprobada |
| Predictivo | Anticipar el agotamiento de recursos | Analizar crecimiento de datos, tiempos de respuesta, espacio y errores recurrentes | Mensual |

### 5.2.1 Priorización de las intervenciones

No todas las incidencias tienen el mismo impacto. La prioridad se determina combinando la probabilidad de ocurrencia con el efecto sobre la clínica. Se establece el siguiente orden de atención:
1. Crítica: pérdida o exposición de datos clínicos, fallo de autenticación, indisponibilidad total del sistema, facturación con montos incorrectos o inventario con descuadre que afecte la atención.
2. Alta: error que impide completar una operación frecuente, como registrar una cita, guardar una factura o consultar un expediente.
3. Media: funcionalidad degradada con una alternativa de trabajo disponible, o inconsistencia que no compromete directamente la seguridad del paciente.
4. Baja: detalle visual, mensaje poco claro, mejora de usabilidad o de rendimiento sin impacto inmediato en la operación.

Las incidencias críticas se atienden de inmediato y con respaldo previo. Las altas se programan en la ventana de mantenimiento más próxima. Las medias y bajas se agrupan en versiones de mejora para evitar cambios aislados que aumenten el riesgo.

## 5.3 Establecimiento del plan de mantenimiento y capacitación

El plan de mantenimiento y capacitación es una herramienta para facilitar y reforzar los conocimientos sobre el funcionamiento del sistema en los diferentes usuarios que tienen acceso a él. Su propósito es que el personal adquiera los conocimientos necesarios sobre las funcionalidades, los controles de seguridad y el procedimiento para reportar incidencias, y que el equipo técnico disponga de una guía para ejecutar las tareas de soporte de forma ordenada.

### 5.3.1 Metodología de trabajo

La ejecución de una actividad de mantenimiento sigue un flujo común, independientemente de su tipo:
1. Registro de la solicitud o incidencia. El usuario o el responsable designado describe el módulo afectado, la fecha, la operación realizada, el resultado esperado, el resultado obtenido y el impacto. No se incluyen datos identificables de pacientes en canales no autorizados.
2. Clasificación y priorización. El responsable técnico determina el tipo de mantenimiento, la severidad, el alcance y los módulos relacionados. Si la incidencia es crítica, se activa el procedimiento de contingencia.
3. Reproducción en ambiente de pruebas. Se intenta reproducir el caso con datos sintéticos en una instancia local o de preproducción. No se experimenta directamente sobre la base de producción.
4. Análisis y propuesta de solución. Se identifica la causa, se evalúan alternativas, se definen los archivos o migraciones que se modificarán y se estima el riesgo del cambio.
5. Aprobación y respaldo. El responsable institucional autoriza la intervención cuando afecta datos, reglas del negocio o infraestructura. Antes de ejecutar, se verifica un respaldo reciente y se confirma que existe un procedimiento de reversión.
6. Implementación controlada. Se aplican los cambios en el ambiente de pruebas, se ejecutan las migraciones en orden y se realizan las pruebas unitarias, funcionales y de regresión correspondientes.
7. Despliegue y verificación. Se publica la versión en producción, se comprueban los flujos afectados y se revisan los registros del servidor y la bitácora.
8. Cierre y documentación. Se registra la intervención con su código, tipo, causa, solución, pruebas, resultado, responsable y fecha. Se actualizan la documentación, los casos de prueba y, si corresponde, el plan de capacitación.

Los ambientes de trabajo son:

| Ambiente | Uso | Regla de operación |
| --- | --- | --- |
| Local (XAMPP) | Desarrollo, pruebas unitarias y reproducción de incidencias | Usar bases descartables y datos sintéticos; no importar datos reales de pacientes |
| Preproducción o instancia aislada | Validación de migraciones, restauraciones y cambios de configuración | Debe ser equivalente a producción en versión de PHP, extensiones y reglas de Apache |
| Producción (VPS) | Operación real de la clínica | Solo cambios autorizados, con respaldo verificado, HTTPS y ventana de mantenimiento |

El proyecto no incluye Docker ni un instalador automático de base de datos. Por ello, la reproducción de un ambiente debe documentar las versiones de PHP, Apache, MySQL/MariaDB, las extensiones requeridas, las variables de .env y las reglas de reescritura de Apache. La metodología de auditoría registra diferencias entre el ambiente local y el VPS: PHP 8.2.12 y MariaDB 10.4.32 en local, frente a PHP 8.4 y MariaDB 10.11.10 en producción, con 1 vCPU y 961 MB de RAM. Esa diferencia es un riesgo de compatibilidad que debe verificarse antes de cada despliegue.

Las herramientas de apoyo son Git para el control de versiones, PHPUnit para las pruebas automatizadas, la bitácora del sistema para las operaciones administrativas, los registros de Apache y PHP para los errores del servidor, las herramientas de MySQL/MariaDB para los respaldos y la consola del navegador para las fallas del frontend. Los scripts de respaldo se ejecutan con las herramientas de MySQL y no dependen de PHP.

El canal oficial para reportar incidencias debe ser definido por la clínica. Mientras no se formalice, toda intervención debe quedar registrada en la bitácora del sistema y comunicada al responsable designado. No se deben utilizar canales informales para enviar capturas, bases de datos o expedientes completos.

### 5.3.2 Actividades programadas

### Cuadro N.º 54. Plan de mantenimiento

| N.º | Actividad | Tipo | Procedimiento y criterio de aceptación | Frecuencia propuesta | Responsable / rol | Recursos |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Verificar los respaldos de bd y segurity | Preventivo | Confirmar que la copia se generó, que el archivo ZIP es legible, que incluye ambas bases y que se almacena fuera del acceso público. Registrar fecha, tipo y resultado. | Diaria o semanal, según el volumen de operaciones | Administrador de base de datos | Scripts de respaldo, herramientas MySQL/MariaDB y almacenamiento protegido |
| 2 | Ejecutar una restauración de prueba | Preventivo | Restaurar una copia en una instancia aislada, comprobar que el proceso finaliza, validar tablas, vistas, procedimientos y datos de prueba. No reemplazar producción durante el ensayo. | Trimestral | Administrador de base de datos y soporte técnico | Ambiente aislado, copia seleccionada y guía de restauración |
| 3 | Revisar bitácora y registros del servidor | Preventivo | Identificar errores reiterados, accesos fallidos, operaciones administrativas anómalas, advertencias de PHP y problemas de disponibilidad. Documentar hallazgos sin copiar datos de pacientes a reportes abiertos. | Semanal y después de cada incidente | Soporte técnico autorizado | Acceso protegido a Apache/PHP y bitácora |
| 4 | Revisar cuentas, roles y permisos | Preventivo | Confirmar que cada usuario tiene el rol mínimo necesario, que las cuentas inactivas están deshabilitadas y que los permisos corresponden a la autorización institucional. | Trimestral y ante cambios de personal | Administrador funcional | Módulos de usuarios, roles, permisos y bitácora |
| 5 | Ejecutar pruebas de regresión | Correctivo y preventivo | Aplicar PHPUnit en una base descartable y repetir los flujos funcionales afectados. En facturación, comprobar tasa de cambio, IVA configurado en .env y movimiento de inventario. | Antes de cada versión y mensualmente | Desarrollo y personal designado | PHPUnit, ambiente de pruebas y casos documentados |
| 6 | Revisar plataforma y dependencias | Adaptativo | Revisar compatibilidad y avisos de soporte de PHP, Composer, Apache y MySQL/MariaDB. Validar la actualización en pruebas y preparar la reversión. | Semestral o ante aviso relevante | Soporte técnico y desarrollo | Ambiente de pruebas, Composer y respaldo verificado |
| 7 | Revisar la seguridad de la aplicación | Preventivo y correctivo | Verificar CSRF, sesiones, cookies, hash de identificadores, cifrado de la API móvil, rate limiting, permisos de archivos y exposición de .env, claves y respaldos. | Semestral y después de un incidente | Desarrollo y soporte técnico | Entorno de pruebas, revisión de código y registros |
| 8 | Mantener la base de datos | Preventivo | Revisar el crecimiento de las tablas, depurar registros temporales de rate limiting, comprobar índices, vistas y procedimientos, y verificar la integridad de las migraciones aplicadas. | Mensual | Administrador de base de datos | Cliente MySQL/MariaDB, bitácora y documentación de migraciones |
| 9 | Actualizar documentación y pruebas | Perfectivo y preventivo | Registrar los cambios, actualizar los casos de prueba, las migraciones y las guías de usuario. Verificar que la documentación describa la versión desplegada. | Con cada cambio y mensualmente | Desarrollo y responsable funcional | Repositorio, manuales y plantillas de registro |
| 10 | Evaluar solicitudes de mejora | Perfectivo | Registrar la necesidad, los usuarios afectados, la prioridad y el criterio de aceptación. Aprobar el alcance antes de desarrollar y actualizar pruebas y documentación. | Según demanda | Representante de la clínica y equipo técnico | Registro de solicitudes y documentación del proyecto |

Las frecuencias son una propuesta inicial, no una política operativa aprobada. La clínica debe ajustarlas según el volumen de datos, la disponibilidad requerida, el espacio de almacenamiento y los recursos disponibles. Los scripts del proyecto admiten respaldos completos, diferenciales, incrementales y de corte de logs binarios en Windows y Linux; la guía documenta un ejemplo de respaldo diferencial cada 15 minutos en Linux, pero no se ha confirmado que ese cron esté instalado en el servidor real.

### 5.3.3 Cronograma semestral de mantenimiento

La siguiente matriz sirve como referencia para un período de seis meses. Las tareas semanales y mensuales se repiten en cada mes indicado; las fechas exactas deben acordarse con la clínica y respetar las ventanas de menor actividad.

### Cuadro N.º 55. Cronograma semestral de mantenimiento

| Actividad | Mes 1 | Mes 2 | Mes 3 | Mes 4 | Mes 5 | Mes 6 |
| --- | --- | --- | --- | --- | --- | --- |
| Verificación de respaldos | X | X | X | X | X | X |
| Revisión de bitácora, registros y accesos | X | X | X | X | X | X |
| Restauración de prueba en ambiente aislado |  |  | X |  |  | X |
| Pruebas funcionales y de regresión | X |  | X |  | X | X |
| Revisión de permisos y cuentas |  | X |  |  | X |  |
| Revisión de plataforma y dependencias |  |  |  |  |  | X |
| Revisión de seguridad de la aplicación |  |  | X |  |  | X |
| Mantenimiento y depuración de la base de datos | X | X | X | X | X | X |
| Actualización de documentación y casos de prueba | X | X | X | X | X | X |
| Evaluación de solicitudes de mejora | X | X | X | X | X | X |

### 5.3.4 Plan de capacitación

Objetivo. Capacitar al personal de la clínica en el uso operativo del sistema, en la administración de sus funciones según el rol y en la resolución de incidencias básicas, de modo que pueda trabajar con autonomía y reportar los problemas por el canal correcto.

Estrategia metodológica. Talleres teórico-prácticos presenciales o virtuales, con demostraciones en vivo, cuentas de prueba, guías rápidas ilustradas y ejercicios sobre datos sintéticos. Se aplicará el principio de aprender haciendo. Cada sesión debe incluir una explicación breve, una demostración, una práctica guiada y un cierre con preguntas.

Dirigido a. Personal administrativo, personal de atención al paciente, personal clínico autorizado, administradores funcionales y personal de soporte designado por la clínica. El contenido debe ajustarse a los permisos reales de cada rol.

### Cuadro N.º 56. Plan de capacitación

| Nombre del tema | Duración | Dirigido a | Contenido temático |
| --- | --- | --- | --- |
| Introducción, seguridad y acceso | 1 hora | Todos los usuarios | Presentación del sistema y de sus módulos; importancia de la confidencialidad; buenas prácticas de contraseña; inicio y cierre de sesión; recuperación de contraseña; bloqueo por intentos fallidos; qué hacer ante un acceso sospechoso. |
| Operación clínica | 2 horas | Personal con permisos clínicos | Registro y consulta de pacientes; citas y disponibilidad; control médico; patologías y síntomas; hospitalización; uso correcto de los datos del paciente y límites de la información que puede compartirse. |
| Operación administrativa | 2 horas | Personal con permisos administrativos | Servicios y especialidades; doctores; insumos, entradas, proveedores y vencidos; facturación en divisa y bolívares; métodos de pago; anulación de facturas; reportes y estadísticas. |
| Administración y continuidad | 2 horas | Administrador funcional y soporte designado | Usuarios, roles y permisos; bitácora; revisión de respaldos; procedimiento de restauración; lectura de errores; escalamiento de incidentes; ventanas de mantenimiento. |
| Manejo de incidencias y soporte de primera línea | 1 hora | Soporte designado y voceros | Cómo describir un problema; datos mínimos que deben registrarse; cómo reproducir un caso; qué información no debe enviarse; cuándo escalar; uso de la bitácora y del formato de mantenimiento. |

### Cuadro N.º 57. Duración de cada actividad

| N.º de taller | Talleres | Duración en días | Duración en horas |
| --- | --- | --- | --- |
| 1 | Introducción, seguridad y acceso<br>Operación clínica | 1 día | 3 horas |
| 2 | Operación administrativa<br>Administración y continuidad<br>Manejo de incidencias | 1 día | 5 horas |

La duración total propuesta es de 8 horas, distribuidas en dos jornadas. Puede fragmentarse en sesiones de una hora si la clínica no puede liberar al personal durante una jornada completa.

Contenido de los talleres

Introducción, seguridad y acceso
- Presentación del equipo responsable y de los participantes.
- Explicación sencilla de la arquitectura: navegador, Apache, PHP, bases bd y segurity, aplicación móvil y servicios externos.
- Ventajas de un uso correcto del sistema y consecuencias de compartir credenciales, dejar sesiones abiertas o enviar datos de pacientes por canales no autorizados.
- Inicio de sesión con usuario y contraseña; recuperación de contraseña; preguntas de seguridad y código enviado al correo, según la configuración vigente.
- Bloqueo temporal por intentos fallidos y conducta esperada ante un bloqueo.
- Navegación por el menú principal y diferencia de opciones según el rol.
- Cierre de sesión y precauciones al usar equipos compartidos.

Operación clínica
- Búsqueda de pacientes por cédula y consulta del historial.
- Registro de pacientes, validación de campos obligatorios y corrección de datos.
- Registro de citas, selección de especialidad, doctor, fecha y horario; consulta de citas del día y citas realizadas.
- Control médico: registro de síntomas, patologías, indicaciones y evolución.
- Hospitalización: ingreso, seguimiento, consumo de insumos y envío a facturación.
- Consulta de reportes clínicos y lectura de la información sin modificar registros históricos.

Operación administrativa
- Servicios médicos y categorías; precios en divisa y su conversión.
- Doctores, especialidades y horarios.
- Insumos: alta, edición, lotes, stock mínimo y vencimientos.
- Entradas de inventario y proveedores; diferencias entre cantidad entrante y disponible.
- Facturación: selección de paciente o cliente, servicios e insumos, tasa de cambio, IVA, métodos de pago, comprobante y anulación.
- Reportes de facturación, insumos, pacientes, citas y estadísticas.
- Buenas prácticas de conciliación y revisión de totales.

Administración y continuidad
- Creación de usuarios, asignación de roles y permisos por módulo.
- Diferencia entre consultar, guardar, editar y eliminar.
- Bitácora: qué se registra, cómo se consulta y para qué sirve en una investigación.
- Respaldo manual desde el módulo de mantenimiento: autenticación adicional, selección del tipo de respaldo y verificación del resultado.
- Restauración: cuándo se autoriza, qué respaldo se elige, cómo se verifica y por qué no debe practicarse sobre producción sin respaldo del estado actual.
- Lectura básica de errores y escalamiento al soporte técnico.

Manejo de incidencias y soporte de primera línea
- Plantilla para reportar: fecha, usuario, módulo, operación, mensaje de error, pasos para reproducir, impacto y evidencia sin datos sensibles.
- Cómo distinguir un error del sistema de un error de datos o de un problema de red.
- Cuándo reiniciar la sesión, cuándo esperar y cuándo escalar.
- Registro en la bitácora y comunicación con el responsable institucional.
- Prohibición de compartir contraseñas, claves, archivos .env, respaldos o expedientes por canales informales.

### Cuadro N.º 58. Cronograma del plan de capacitación

| Objetivo | Responsable | Recursos | Fecha propuesta |
| --- | --- | --- | --- |
| Realizar el primer taller: introducción, seguridad, acceso y operación clínica | Equipo de desarrollo y responsable designado por la clínica | Equipo con navegador, proyector, guía rápida, cuentas de prueba y datos sintéticos | Primera quincena de diciembre de 2026, por confirmar |
| Realizar el segundo taller: operación administrativa, administración y manejo de incidencias | Equipo de desarrollo y administrador funcional | Equipo con navegador, guía de respaldos, cuenta de administrador de pruebas y formato de incidencias | Segunda quincena de diciembre de 2026, por confirmar |
| Evaluar la capacitación y registrar asistencia | Responsable funcional de la clínica | Lista de asistencia, cuestionario breve y registro de observaciones | Al cierre de cada taller |

Las fechas son una propuesta. Deben confirmarse con la clínica, que definirá los participantes, el horario, la modalidad y la persona facilitadora. La capacitación debe realizarse con cuentas y datos de prueba; no se deben mostrar expedientes reales ni ejecutar restauraciones sobre la base de producción.

### 5.3.5 Cronograma operativo del primer trimestre

El siguiente cronograma traduce el plan semestral a las primeras trece semanas de operación. Es una referencia de trabajo y no sustituye la aprobación institucional.

### Cuadro N.º 59. Cronograma operativo de mantenimiento

> **Pendiente:** completar el cronograma operativo del primer trimestre.

## 5.4 Informe de resultados del Mantenimiento y Capacitación. Formatos

Los siguientes registros documentan intervenciones realizadas sobre el proyecto. Se elaboraron a partir del historial de cambios del repositorio, de las migraciones de base de datos, de la documentación de respaldo y de los hallazgos de la auditoría. No sustituyen el reporte de incidentes de la clínica ni constituyen una certificación de que todas las tareas estén cerradas. Cada registro debe completarse con la firma del técnico responsable y con la referencia al documento o commit actualizado.

### Cuadro N.º 60. Descripción de Mantenimiento M-001

| Campo | Información |
| --- | --- |
| Código de mantenimiento | M-001 |
| Tipo de mantenimiento | Correctivo y preventivo de seguridad |
| Detalles técnicos | Revisión y corrección de vulnerabilidades críticas en consultas SQL, salida de datos, sesiones, CSRF, cookies y cabeceras HTTP. |
| Fallas encontradas | La revisión de seguridad identificó riesgos de inyección SQL, ejecución de scripts en respuestas, peticiones sin token CSRF, cookies sin atributos de protección y ausencia de cabeceras de seguridad. |
| Solución | Parametrización de consultas, validación y escape de salidas, verificación de CSRF en operaciones mutantes, endurecimiento de sesiones y cookies, y configuración de cabeceras en .htaccess. |
| Cambio en el sistema | Fecha: 31-08-2026. Cambio: controladores, modelos, rutas, configuración de Apache y pruebas de seguridad. |
| Descripción | Se estableció una línea base de seguridad antes de continuar con las pruebas funcionales y de carga. Las correcciones redujeron la superficie de ataque y permitieron que las pruebas posteriores se ejecutaran sobre una versión más robusta. |
| Fecha y firma del técnico | ______________________________ |
| Documento actualizado | src/controllers/, src/modelos/, src/config/Rutas.php, .htaccess, tests/ |

### Cuadro N.º 61. Descripción de Mantenimiento M-002

| Campo | Información |
| --- | --- |
| Código de mantenimiento | M-002 |
| Tipo de mantenimiento | Preventivo y perfectivo |
| Detalles técnicos | Implementación del respaldo y la restauración de las bases bd y segurity con respaldos completos, diferenciales, incrementales y corte de logs binarios. |
| Fallas encontradas | Las copias dependían de procedimientos manuales, no existía un punto de control para los respaldos diferenciales, no se contemplaba el almacenamiento externo y la restauración no estaba integrada al sistema. |
| Solución | Creación de ModeloMantenimiento con checkpoints de binlog, generación de archivos ZIP, scripts para Windows y Linux, copia a almacenamiento externo con rclone, restauración interactiva y registro en bitácora. |
| Cambio en el sistema | Fecha: 03-09-2026 a 06-09-2026. Cambio: módulo de mantenimiento, scripts de respaldo y documentación de operación. |
| Descripción | El sistema pasó de depender de copias manuales a disponer de un procedimiento documentado y ejecutable desde consola o desde el módulo de mantenimiento. La restauración se mantiene como operación interactiva y requiere autorización. |
| Fecha y firma del técnico | ______________________________ |
| Documento actualizado | src/modelos/ModeloMantenimiento.php, database/cron_backup.php, database/cron_restore.php, scripts/backups/, src/vistas/vistaMantenimiento/ |

### Cuadro N.º 62. Descripción de Mantenimiento M-003

| Campo | Información |
| --- | --- |
| Código de mantenimiento | M-003 |
| Tipo de mantenimiento | Correctivo de seguridad |
| Detalles técnicos | Sustitución de identificadores numéricos expuestos en URLs, formularios y respuestas por identificadores Hashids, con validación de integridad al decodificar. |
| Fallas encontradas | Los enlaces y peticiones mostraban identificadores internos de pacientes, facturas, citas, usuarios y otros registros. La manipulación directa de esos valores permitía inferir la estructura de la base y probar accesos a registros ajenos. |
| Solución | Implementación de hashId() y unhashId() en los helpers, hash de los identificadores antes de enviarlos a la vista o a JSON, decodificación en los controladores y excepción controlada cuando el valor fue alterado. |
| Cambio en el sistema | Fecha: 26-09-2026 a 28-09-2026. Cambio: helpers, controladores, vistas y pruebas de identificadores. |
| Descripción | Se redujo la exposición de la estructura interna de la base de datos y se agregó una validación que impide operar con identificadores manipulados. La medida se complementó con pruebas específicas para valores alterados. |
| Fecha y firma del técnico | ______________________________ |
| Documento actualizado | src/config/helpers.php, tests/ids_test.php, controladores y vistas del sistema |

### Cuadro N.º 63. Descripción de Mantenimiento M-004

| Campo | Información |
| --- | --- |
| Código de mantenimiento | M-004 |
| Tipo de mantenimiento | Correctivo |
| Detalles técnicos | Corrección del cálculo de facturación en bolívares y divisas, persistencia de la tasa de cambio, del IVA aplicado y del doctor que atendió cada servicio. |
| Fallas encontradas | El navegador enviaba precios unitarios en divisa y el total en bolívares; el modelo comparaba ambos valores sin convertir, por lo que la validación de totales fallaba. El comprobante recalculaba el IVA con un porcentaje fijo de 30 % y los importes se almacenaban como FLOAT, con riesgo de diferencias por redondeo. Además, el detalle no guardaba el doctor y el comprobante podía mostrar solo el primer servicio. |
| Solución | Migraciones 002 y 003: columnas personal_id_personal, iva_aplicado, tasa_iva, tipo_cambio y precio_divisa; conversión de importes a DECIMAL(12,2); uso de la tasa IVA_TASA del entorno; ajuste del modelo, del comprobante y de las pruebas de facturación. |
| Cambio en el sistema | Fecha: 27-10-2026 a 02-11-2026. Cambio: esquema bd, ModeloFactura, generación de PDF y pruebas de cálculo. |
| Descripción | La facturación quedó alineada co n la moneda en que se capturan los precios y con la moneda en que se cobra. La tasa aplicada se conserva para auditoría y el IVA dejó de depender de un valor fijo en el código. Antes de desplegar la migración se debe respaldar la base y aplicarla en orden. |
| Fecha y firma del técnico | ______________________________ |
| Documento actualizado | database/migraciones/002_factura_integridad.sql, database/migraciones/003_factura_tipo_cambio.sql, src/modelos/ModeloFactura.php, src/config/FacturaPdf.php, tests/FacturaInsertarTest.php, tests/factura_calculo_test.php |

### Cuadro N.º 64. Descripción de Mantenimiento M-005

| Campo | Información |
| --- | --- |
| Código de mantenimiento | M-005 |
| Tipo de mantenimiento | Correctivo de seguridad |
| Detalles técnicos | Endurecimiento de la carga de imágenes de doctores, usuarios e insumos. |
| Fallas encontradas | La validación de archivos no era suficientemente estricta. Existía riesgo de subir archivos con extensión o tipo MIME falsificados, nombres predecibles o contenido no permitido, con posible exposición o reemplazo de archivos. |
| Solución | Validación centralizada en ImagenUpload, comprobación de extensión, tipo MIME, tamaño y cantidad de píxeles, generación de nombres aleatorios, uso de rutas de destino fijas y pruebas con archivos válidos e inválidos. |
| Cambio en el sistema | Fecha: 29-10-2026. Cambio: configuración de carga, controladores de doctores, usuarios e insumos y pruebas de imagen. |
| Descripción | Se redujo el riesg o de que un archivo malicioso se almacenara en el servidor o se mostrara como parte de la interfaz. La medida debe complementarse con la revisión de permisos del directorio de imágenes y con pruebas periódicas con archivos maliciosos en un entorno aislado. |
| Fecha y firma del técnico | ______________________________ |
| Documento actualizado | src/config/ImagenUpload.php, controladores de usuarios, doctores e insumos, tests/ImagenUploadTest.php |

### Cuadro N.º 65. Descripción de Mantenimiento M-006

| Campo | Información |
| --- | --- |
| Código de mantenimiento | M-006 |
| Tipo de mantenimiento | Correctivo y preventivo |
| Detalles técnicos | Corrección del flujo de recuperación de contraseña para evitar envíos duplicados, bloqueos indebidos y lógica repetida. |
| Fallas encontradas | Al reintentar la recuperación después de un error, el flujo podía reenviar la solicitud o bloquear al usuario; además, la lógica estaba duplicada en varios puntos, lo que dificultaba mantener el mismo comportamiento y las mismas validaciones. |
| Solución | Unificación del flujo de recuperación, control de reintentos, validación de sesión y token, uso de la configuración de correo del entorno y pruebas del caso exitoso y de los casos de error. |
| Cambio en el sistema | Fecha: 01-11-2026 a 03-11-2026. Cambio: controlador, modelo, vistas y pruebas de recuperación. |
| Descripción | El usuario puede recuperar su contraseña sin quedar bloqueado por un reintento legítimo, y el sistema evita reenvíos innecesarios. La bitácora y el rate limiting complementan el control de intentos. |
| Fecha y firma del técnico | ______________________________ |
| Documento actualizado | src/controllers/ControllerRecuperarContr.php, src/modelos/ModeloRecuperarContr.php, src/config/Mailer.php, tests/RecuperarContrTest.php |

### Cuadro N.º 66. Descripción de Mantenimiento M-007

| Campo | Información |
| --- | --- |
| Código de mantenimiento | M-007 |
| Tipo de mantenimiento | Correctivo y preventivo |
| Detalles técnicos | Corrección de la integridad del inventario y del descuento de lotes desde facturación y hospitalización. |
| Fallas encontradas | El descuento de insumos podía realizarse sin validar el stock disponible ni el lote real. El procedimiento DescontarLotes dejaba la factura guardada si el stock no alcanzaba, y el consumo desde hospitalización no filtraba lotes vencidos o inactivos. |
| Solución | Validación de stock antes de confirmar, reserva FIFO de lotes con bloqueo FOR UPDATE, actualización del procedimiento para que falle cuando no haya existencia, filtros de insumo activo, entrada activa y lote no vencido, y pruebas de regresión de inventario. |
| Cambio en el sistema | Fecha: 03-11-2026. Cambio: procedimiento almacenado, modelos de factura, insumo y hospitalización, y pruebas de lotes. |
| Descripción | Se evitó que una factura quedara regist rada sin descontar el inventario y se mejoró la trazabilidad del lote consumido. La auditoría de inventario dejó hallazgos adicionales que se mantienen en el backlog correctivo, por lo que este registro no debe considerarse un cierre definitivo del módulo. |
| Fecha y firma del técnico | ______________________________ |
| Documento actualizado | database/migraciones/002_factura_integridad.sql, src/modelos/ModeloFactura.php, src/modelos/ModeloInsumo.php, src/modelos/ModeloHospitalizacion.php, tests/InventarioLotesTest.php |

### Cuadro N.º 67. Descripción de Mantenimiento M-008

| Campo | Información |
| --- | --- |
| Código de mantenimiento | M-008 |
| Tipo de mantenimiento | Adaptativo y correctivo |
| Detalles técnicos | Ajuste de rutas sin prefijo, validación CSRF en PHP-FPM y paridad entre el ambiente local y el VPS. |
| Fallas encontradas | La aplicación asumía la carpeta del proyecto en la URL y el manejo del token CSRF no se comportaba igual en Apache con PHP-FPM. Esas diferencias podían producir enlaces rotos, rechazos de formularios o comportamientos distintos entre local y producción. |
| Solución | Normalización de rutas y de la URL base, envío del token CSRF por campo y por cabecera, verificación con hash_equals(), ajuste de la configuración de Apache/PHP y pruebas en ambos entornos. |
| Cambio en el sistema | Fecha: 04-11-2026. Cambio: Rutas, index.php, .htaccess, vistas y controladores con operaciones mutantes. |
| Descripción | Se mejoró la portabilida d de la aplicación entre el servidor local y el VPS, y se redujo el riesgo de que una operación fuera rechazada por una diferencia de configuración. La verificación debe repetirse cada vez que cambie el dominio, el servidor o el método de ejecución de PHP. |
| Fecha y firma del técnico | ______________________________ |
| Documento actualizado | src/config/Rutas.php, index.php, .htaccess, README.md |

### Registros MIDI (M-009 a M-012)

Estos registros cubren el componente inteligente y complementan los M-001 a M-008 del sistema PHP. Se documentan aquí para que el plan de mantenimiento no quede limitado al sistema de gestión.

| Código | Tipo | Contenido | Evidencia | Estado |
|---|---|---|---|---|
| **M-009** | Correctivo/preventivo de seguridad | Dos capas `alcance`/`guard`, rechazo estándar, saneado de salida y pruebas adversarias. | `ai/alcance.py`, `ai/guard.py`, `tests/test_guard.py`, `tests/test_guard_api.py`, `tests/test_alcance.py`. | Implementado; 268 pruebas en verde y 5/5 ataques bloqueados en la evaluación. |
| **M-010** | Preventivo/perfectivo | Evidencia por `consulta`/`turno`, confianza con componentes, validación opcional, propuestas y aprendizaje automático de dominios. | `storage/migrations/001`–`004`, `ai/dominios.py`, `storage/dominios_aprendidos.py`, `tests/test_evidencia_turno.py`, `tests/test_validaciones.py`, `tests/test_propuestas.py`, `tests/test_dominios_aprendidos.py`. | Implementado; 7 dominios de semilla, evaluación con accuracy 0,96 y dataset card en `docs/12`. |
| **M-011** | Preventivo | Backup SQLite con `.backup`, checksums, GFS y copia remota; restauración pendiente. | `scripts/backup_midi.sh`, `docs/06`, `docs/07`. | Script listo; falta ejecución 02:00 y simulacro de restauración en el VPS. |
| **M-012** | Perfectivo | Corrección de enlaces, contratos `EGM.md`, `docs/02`, `docs/03`, documentación de operación, dataset card y preguntas de jurado. | `2026-12-03_DRIFT_REPORT.md`, `docs/03`, `docs/08`, `docs/10`, `docs/12`, `docs/13`. | Implementado; cronograma y referencias de `docs/09` siguen pendientes. |

**Detalle de ejecución (2026-12-03):**

- **M-009:** se separaron alcance benigno y ataque, se estandarizó el rechazo y se añadieron pruebas de ataque, benigno, saludo y negación. La evaluación reporta 100 % en las cuatro categorías de seguridad.
- **M-010:** se incorporó evidencia por turno, confianza explicable, validación opcional, propuestas y el aprendizaje automático de dominios con auditoría y reversión. Se amplió la KB a siete dominios y se evaluó con `scripts/evaluar_componente.py`.
- **M-011:** el script de backup está listo, pero la ejecución programada y el simulacro de restauración siguen pendientes en el VPS.
- **M-012:** se corrigieron enlaces y contratos, se agregaron `docs/10`, `docs/12` y `docs/13`, y se mantiene el drift report como evidencia. El cronograma y las referencias de este plan siguen marcados como pendientes.

### 5.4.1 Matriz de defectos pendientes del mantenimiento correctivo

La auditoría de facturación, citas, control médico e inventario identificó hallazgos que no forman parte de los registros anteriores o que requieren una corrección adicional. Se incorporan al backlog para que el plan no presente un estado de cierre que no corresponde.

### Cuadro N.º 68. Defectos y observaciones pendientes

| Código | Módulo | Descripción resumida | Severidad | Acción propuesta |
| --- | --- | --- | --- | --- |
| INV-01 | Entradas | La papelera y los listados dependen de una vista que exige insumo activo y lote no vencido; una entrada desactivada con lote vencido no aparece ni se puede restaurar. | Media | Separar la consulta histórica de la vista operativa y permitir la restauración sin alterar el stock. |
| INV-02 | Entradas | El listado filtra estado='ACT' sobre una vista que excluye lotes vencidos; los registros históricos con estado REC no se muestran. | Media | Revisar el estado de las entradas y alinear la vista con el listado. |
| INV-03 | Inventario | Ante un fallo de base de datos, algunos listados responden 200 con arreglo vacío y otros producen 500 sin cuerpo. | Media | Implementar un manejo de errores uniforme con respuesta JSON y código HTTP controlado. |
| INV-04 | Proveedores | Los controladores solo capturan InvalidArgumentException; un tipo no escalar o un campo obligatorio ausente puede producir 500. | Alta | Validar campos obligatorios y capturar Throwable; probar arreglos y valores vacíos. |
| INV-05 | Inventario | Las respuestas JSON no declaran Content-Type: application/json. | Baja | Fijar el tipo de contenido en el router o en cada respuesta. |
| INV-06 | Inventario | La caducidad no se persiste como estado; la disponibilidad depende del filtro de la vista. | Baja | Documentar la regla y evaluar un estado de lote o una política explícita. |
| INV-07 | Proveedores | setRif() no valida el formato; la validación solo existe en el navegador. | Media | Validar el RIF en el servidor antes de persistir. |
| INV-08 | Entradas | El alias id_insumo_e no se incluye en setHashKeys() y expone un identificador numérico. | Baja | Agregar el alias al hash de salida. |
| INV-09 | Inventario | Un insumo activo sin lotes elegibles desaparece de la vista en lugar de mostrarse con stock 0. | Media | Cambiar la consulta a un LEFT JOIN o a una vista que conserve el insumo. |
| INV-10 | Hospitalización | El consumo elige el lote por fecha de ingreso sin filtrar vencimiento ni estado, y el lote registrado puede no ser el descontado. | Alta | Unificar la reserva de lotes con el flujo de facturación y registrar el lote real. |
| INV-11 | Inventario | La estructura de error no es uniforme: conviven JSON con 200, 409, 403 y 500 sin cuerpo. | Media | Definir un contrato único de respuesta y aplicarlo en todos los módulos. |
| R-I11 | Hospitalización | La devolución de insumos asigna la cantidad en lugar de sumarla al lote consumido. | Alta | Corregir el procedimiento y probar devoluciones parciales y totales. |
| R-I14 | Proveedores | La validación lanza una excepción genérica que los controladores no capturan. | Alta | Homogeneizar las excepciones y el manejo de errores. |
| R-I02 | Entradas | La edición aplica un tope silencioso cuando la cantidad nueva es menor que lo consumido. | Media | Rechazar la operación con un mensaje funcional. |

Los códigos y las descripciones provienen de la evaluación de las planillas de auditoría de facturación, citas, control médico e inventario. Antes de corregirlos se debe reproducir cada caso en un ambiente aislado, registrar el resultado y actualizar las pruebas automatizadas correspondientes.

### 5.4.2 Formato de registro de mantenimiento

Toda intervención debe documentarse con la siguiente plantilla. El código debe ser único y consecutivo; el registro debe conservarse junto con la evidencia de las pruebas.

### Cuadro N.º 69. Formato de registro de mantenimiento

| Campo | Información que debe registrarse |
| --- | --- |
| Código y fecha | Identificador único de la intervención y fecha de inicio y cierre |
| Tipo | Preventivo, correctivo, adaptativo, perfectivo o predictivo |
| Módulo o componente | Pacientes, citas, facturación, inventario, base de datos, servidor, respaldo, entre otros |
| Solicitud o hallazgo | Descripción breve y reproducible, sin datos identificables innecesarios |
| Impacto y prioridad | Efecto sobre la atención, las operaciones, la disponibilidad, la seguridad o la confidencialidad |
| Responsable y autorización | Persona técnica ejecutora y aprobación institucional cuando corresponda |
| Procedimiento y recursos | Archivos, migraciones, respaldo utilizado, ambiente y herramientas |
| Pruebas y evidencia | Casos ejecutados, resultado esperado, resultado obtenido y evidencia protegida |
| Resultado y seguimiento | Estado, fecha de retesteo, pendientes y responsable del seguimiento |
| Aprobación de cierre | Confirmación del responsable funcional y técnico designado |

### 5.4.3 Indicadores de seguimiento

Para evaluar la eficacia del plan se propone medir los siguientes indicadores. La línea base debe establecerse durante el primer trimestre; no se asignan valores iniciales porque no se dispone de una medición histórica consolidada.

### Cuadro N.º 70. Indicadores del plan de mantenimiento

| Indicador | Frecuencia | Forma de cálculo | Meta propuesta |
| --- | --- | --- | --- |
| Incidentes registrados por severidad | Mensual | Conteo de casos críticos, altos, medios y bajos | Reducir la reincidencia de casos críticos |
| Tiempo medio de corrección | Mensual | Suma del tiempo de atención dividida entre los casos cerrados | Definir según la severidad |
| Porcentaje de respaldos exitosos | Semanal | Respaldos válidos divididos entre respaldos programados | 100 % de los programados |
| Restauraciones verificadas | Trimestral | Restauraciones completadas y validadas en ambiente aislado | Al menos una por trimestre |
| Defectos abiertos y cerrados | Mensual | Conteo del backlog y de los cierres verificados | Reducir el backlog de severidad alta |
| Cobertura de pruebas por módulo | Por versión | Métodos y casos ejecutados divididos entre los casos definidos | Aumentar la cobertura de los módulos críticos |
| Asistencia a capacitación | Por taller | Asistentes divididos entre convocados | Al menos 90 % del personal convocado |
| Disponibilidad del sistema | Mensual | Tiempo operativo dividido entre el tiempo planificado | Acordar con la clínica |

### 5.4.4 Resultados, limitaciones y estado de la capacitación

Los registros M-001 a M-008 documentan intervenciones de seguridad, respaldo, facturación, inventario, imágenes y recuperación de contraseña. Sin embargo, el plan no puede declararse completamente ejecutado. Persisten las siguientes limitaciones:
- No se encontró evidencia de una restauración de respaldo completa y verificada en un ambiente aislado. La existencia de los scripts y del módulo de mantenimiento no demuestra por sí sola que la recuperación funcione.
- No se confirmó que el respaldo automático esté programado en el servidor real ni que se conserve una copia fuera del servidor de la clínica.
- La auditoría registra pruebas funcionales pendientes en algunos módulos, la comparación paralela entre la interfaz web y la API como planificada, la aceptación y la usabilidad como pendientes por falta de participantes, y la validación en iOS como pendiente.
- El backlog de inventario y proveedores conserva hallazgos de severidad alta que requieren corrección y retesteo.
- Las fechas de capacitación, los participantes y la persona facilitadora no están confirmados. Las fechas propuestas en este documento deben validarse con la clínica.
- No se dispone de una medición histórica de disponibilidad, tiempos de respuesta ni volumen de incidentes que permita fijar metas cuantitativas definitivas.

La capacitación debe cerrarse con una lista de asistencia, una evaluación breve y un registro de las dudas recurrentes. Esas dudas deben alimentar la actualización de las guías y, cuando corresponda, el backlog de mejoras.

## 5.5 Información por confirmar

Antes de aprobar este plan como política operativa, la clínica y el equipo técnico deben definir los siguientes puntos:
1. Responsable institucional de soporte, administrador funcional y canal oficial para reportar incidencias.
2. Frecuencia aprobada, período de retención y ubicación protegida de los respaldos, incluida la copia fuera del servidor.
3. Objetivos de recuperación: tiempo máximo de interrupción aceptable y cantidad máxima de datos que se puede perder.
4. Estado real de la programación automática de respaldos y fecha de la última restauración verificada.
5. Ventanas de mantenimiento y procedimiento de comunicación a los usuarios.
6. Fechas, participantes, modalidad y facilitador de los talleres de capacitación.
7. Roles y permisos reales de producción, ya que la base de ejemplo contiene roles de prueba que no deben trasladarse al ambiente de la clínica.
8. Lugar, fecha y responsables de las firmas de los registros de mantenimiento.
9. Tratamiento de los datos de salud conforme a la normativa aplicable y a las autorizaciones institucionales.
10. Estado de las pruebas pendientes: funcionales en algunos módulos, paralelo web/API, aceptación, usabilidad y aplicación móvil en iOS.
11. Verificación de que .env, src/config/keys/, src/config/backups/ y los archivos ZIP de respaldo no sean accesibles desde el navegador. La regla actual de Apache bloquea archivos .sql, pero debe comprobarse explícitamente el resto de rutas sensibles.
12. Configuración de producción del WebSocket. La referencia actual apunta a ws://localhost:8080, adecuada para desarrollo, pero no para usuarios remotos ni para un sitio servido por HTTPS. Se requiere wss:// detrás de un proxy TLS, autenticación y restricciones de red antes de exponerlo.
13. Paridad de versiones entre local y producción. La metodología registra PHP 8.2.12 y MariaDB 10.4.32 en local, frente a PHP 8.4 y MariaDB 10.11.10 en el VPS; cualquier diferencia debe probarse antes de desplegar.

## Conclusión técnica

El mantenimiento es una fase esencial para cualquier proyecto de software. En el Sistema de Gestión del Centro de Especialidades Médicas Jehová Rafa, su finalidad es conservar la operatividad, la seguridad y la calidad de una aplicación que administra información clínica y financiera. Los registros presentados muestran que el sistema evolucionó a partir de correcciones concretas: se endureció la seguridad, se sustituyeron identificadores expuestos, se corrigió la facturación, se protegió la carga de imágenes, se mejoró la recuperación de contraseña, se fortaleció el inventario y se documentó el respaldo de las bases de datos.

El plan también deja explícito lo que falta. La existencia de scripts de respaldo no equivale a una recuperación probada; la ejecución de pruebas no elimina los hallazgos pendientes; y la capacitación no se considera completada hasta que la clínica confirme fechas, participantes y evaluación. La aprobación institucional de responsables, frecuencias, recursos y procedimientos de recuperación es la condición para que este documento pase de ser una propuesta técnica a una política operativa.

Ningún cambio sobre datos clínicos, facturación o infraestructura productiva debe ejecutarse sin autorización, sin respaldo verificado y sin un procedimiento de validación y reversión. Esa disciplina es la que permite que el sistema siga siendo confiable para la clínica y para los pacientes.

## Referencias consultadas

> **Pendiente:** completar las referencias consultadas.
