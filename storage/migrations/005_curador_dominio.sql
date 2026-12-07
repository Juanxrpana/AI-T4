-- Procedencia de la base de conocimiento: curador responsable.
--
-- `origen` ya distingue seed/aprendido; `curador` registra quién responde
-- por la curaduría. Los dominios existentes se completan de forma aditiva.

ALTER TABLE dominio ADD COLUMN curador TEXT;

UPDATE dominio SET curador = CASE
    WHEN origen = 'aprendido' THEN COALESCE(
        (
            SELECT da.generado_por
            FROM dominio_aprendido da
            WHERE da.dominio_id = dominio.id
              AND da.generado_por IS NOT NULL
            ORDER BY da.id DESC
            LIMIT 1
        ),
        'aprendizaje automático'
    )
    ELSE 'Equipo MIDI'
END
WHERE curador IS NULL OR TRIM(curador) = '';
