# Migraciones SQL

Los archivos `*.sql` de este directorio se aplican en orden lexicográfico una
sola vez. `storage/db.py` registra su checksum en `schema_migrations` y falla si
un archivo ya aplicado cambia.

El esquema base de la Fase 1 vive en `storage/schema.sql` (idempotente). Las
fases siguientes añaden archivos aquí: `001_evidencia_y_outbox.sql`,
`002_validaciones_propuestas.sql`, `003_normalizacion_operativa.sql` y
`004_aprendizaje_dominios.sql`.
