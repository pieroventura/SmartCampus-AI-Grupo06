-- SOLO lectura. Seleccionar antes la BD SmartCampus correspondiente.
SELECT DATABASE() AS base_actual, VERSION() AS motor;
SELECT TABLE_NAME,ENGINE FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE()
AND TABLE_NAME IN ('roles','usuarios','ubicaciones','categorias','subcategorias','incidencias','evidencias','clasificaciones','historial_estados','auditorias') ORDER BY TABLE_NAME;
SELECT COLUMN_NAME,COLUMN_TYPE,IS_NULLABLE FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='clasificaciones' AND COLUMN_NAME IN ('modalidad','lote');
SELECT TABLE_NAME,INDEX_NAME,SEQ_IN_INDEX,COLUMN_NAME FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA=DATABASE() AND INDEX_NAME='idx_clasificaciones_lote' ORDER BY TABLE_NAME,SEQ_IN_INDEX;
SELECT estado,COUNT(*) total FROM incidencias GROUP BY estado;
SELECT modalidad,COUNT(*) ejecuciones,SUM(salida IS NOT NULL) respuestas_validas,SUM(error IS NOT NULL) errores FROM clasificaciones GROUP BY modalidad;
SELECT c.id,c.incidencia_id,c.modalidad,c.lote,c.modelo,c.tiempo_ms,c.error,c.decision,c.fecha FROM clasificaciones c ORDER BY c.id DESC LIMIT 30;
