-- SMARTCAMPUS AI - UNIDAD III / migración A+B+C (MySQL 8.0.16+; MariaDB 10.6+).
-- Para una BD COMPLETA de U2 o una BD U3 que ya tenga las tablas principales.
-- Seleccionar la BD correcta y hacer respaldo ANTES de ejecutar.
-- No usa CREATE DATABASE, DROP, DELETE ni cambia IDs o contraseñas.
-- Operaciones idempotentes: si ya existe cada elemento, ejecuta un SELECT informativo.
-- No es un reparador de una instalación incompleta: si faltan tablas, DETENERSE.
SET NAMES utf8mb4;
SET @sc_schema = DATABASE();
SET @sc_sql = IF(
  EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=@sc_schema AND TABLE_NAME='clasificaciones' AND COLUMN_NAME='modalidad'),
  'SELECT ''modalidad ya existe'' AS migracion',
  'ALTER TABLE clasificaciones ADD COLUMN modalidad ENUM(''reglas'',''texto'',''imagen'',''multimodal'') NULL AFTER metodo');
PREPARE sc_mig FROM @sc_sql; EXECUTE sc_mig; DEALLOCATE PREPARE sc_mig;
SET @sc_sql = IF(
  EXISTS(SELECT 1 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=@sc_schema AND TABLE_NAME='clasificaciones' AND COLUMN_NAME='lote'),
  'SELECT ''lote ya existe'' AS migracion',
  'ALTER TABLE clasificaciones ADD COLUMN lote CHAR(32) NULL AFTER modalidad');
PREPARE sc_mig FROM @sc_sql; EXECUTE sc_mig; DEALLOCATE PREPARE sc_mig;
SET @sc_sql = IF(
  EXISTS(SELECT 1 FROM information_schema.STATISTICS WHERE TABLE_SCHEMA=@sc_schema AND TABLE_NAME='clasificaciones' AND INDEX_NAME='idx_clasificaciones_lote'),
  'SELECT ''indice ya existe'' AS migracion',
  'ALTER TABLE clasificaciones ADD INDEX idx_clasificaciones_lote (incidencia_id,lote,id)');
PREPARE sc_mig FROM @sc_sql; EXECUTE sc_mig; DEALLOCATE PREPARE sc_mig;
UPDATE clasificaciones SET modalidad = CASE WHEN metodo='reglas' THEN 'reglas' ELSE 'texto' END
WHERE modalidad IS NULL;
SELECT COLUMN_NAME,COLUMN_TYPE FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=@sc_schema AND TABLE_NAME='clasificaciones' AND COLUMN_NAME IN ('modalidad','lote');
