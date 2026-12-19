-- SMARTCAMPUS AI - UNIDAD III / PARTE A
-- Antes: seleccionar la base de SmartCampus que YA existe y realizar copia de seguridad.
-- Ejecutar una sola vez. Conserva todas las filas y las relaciones existentes.
ALTER TABLE clasificaciones
    ADD COLUMN modalidad ENUM('reglas','texto','imagen','multimodal') NULL AFTER metodo,
    ADD COLUMN lote CHAR(32) NULL AFTER modalidad,
    ADD INDEX idx_clasificaciones_lote (incidencia_id, lote, id);
UPDATE clasificaciones SET modalidad = CASE WHEN metodo='reglas' THEN 'reglas' ELSE 'texto' END
WHERE modalidad IS NULL;
-- Las ejecuciones de U2 conservan lote NULL. Las de U3 reciben un identificador común.
