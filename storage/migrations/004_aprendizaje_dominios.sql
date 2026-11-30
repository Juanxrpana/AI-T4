-- Aprendizaje automático de dominios clínicos desde el flujo general.
--
-- El dominio aprendido vive en las tablas normalizadas existentes
-- (`dominio` + `dominio_*`). Aquí solo se guarda su procedencia y la
-- configuración del aprendizaje, sin columnas JSON.
--
-- `dominio.origen` distingue los dominios sembrados de los aprendidos.
-- `dominio_aprendido` permite auditar y revertir sin borrar conocimiento.

ALTER TABLE dominio ADD COLUMN origen TEXT NOT NULL DEFAULT 'seed';
ALTER TABLE dominio ADD COLUMN confianza REAL;

CREATE TABLE IF NOT EXISTS dominio_aprendido (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dominio_id INTEGER NOT NULL
        REFERENCES dominio(id) ON DELETE CASCADE,
    consulta_id INTEGER
        REFERENCES consulta(id) ON DELETE SET NULL,
    evidencia_turno_id INTEGER
        REFERENCES evidencia_turno(id) ON DELETE SET NULL,
    motivo TEXT NOT NULL,
    especialidad TEXT,
    confianza REAL,
    generado_por TEXT,
    estado TEXT NOT NULL DEFAULT 'activo'
        CHECK (estado IN ('activo', 'revertido')),
    creada_en TEXT NOT NULL,
    revertido_en TEXT,
    revertido_por TEXT
);

CREATE INDEX IF NOT EXISTS idx_dominio_aprendido_dominio
    ON dominio_aprendido (dominio_id);
CREATE INDEX IF NOT EXISTS idx_dominio_aprendido_estado
    ON dominio_aprendido (estado);

CREATE TABLE IF NOT EXISTS config_aprendizaje (
    clave TEXT PRIMARY KEY,
    valor TEXT NOT NULL,
    actualizado_en TEXT NOT NULL
);

INSERT OR IGNORE INTO config_aprendizaje (clave, valor, actualizado_en) VALUES
    ('activo', '1', datetime('now')),
    ('min_preguntas', '3', datetime('now')),
    ('similitud_duplicado', '0.65', datetime('now')),
    ('max_por_conversacion', '1', datetime('now'));
