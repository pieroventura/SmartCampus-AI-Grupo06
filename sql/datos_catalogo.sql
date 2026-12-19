-- Solo catálogos iniciales para una BD nueva sin cuentas de demostración.
-- Seleccionar la BD existente; ejecutar una sola vez sobre tablas de catálogo vacías.
SET NAMES utf8mb4;
START TRANSACTION;
INSERT INTO roles (id, nombre) VALUES
(1,'estudiante'),(2,'docente'),(3,'administrativo'),
(4,'tecnico'),(5,'supervisor'),(6,'administrador');

INSERT INTO categorias (id, nombre) VALUES
(1,'Infraestructura'),(2,'Tecnologia'),(3,'Mobiliario'),
(4,'Limpieza'),(5,'Seguridad'),(6,'Servicios');

INSERT INTO subcategorias (categoria_id, nombre) VALUES
(1,'Iluminacion'),(1,'Instalaciones electricas'),(1,'Puertas y ventanas'),
(2,'Computadoras'),(2,'Proyectores'),(2,'Red e internet'),
(3,'Sillas'),(3,'Mesas'),(3,'Escritorios'),
(4,'Residuos'),(4,'Limpieza de ambientes'),
(5,'Accesos'),(5,'Senalizacion'),
(6,'Agua'),(6,'Servicios higienicos');

INSERT INTO ubicaciones (id, nombre, descripcion) VALUES
(1,'Pabellon A - Aula 302','Ubicacion de ejemplo'),
(2,'Laboratorio de Computo 1','Ubicacion de ejemplo'),
(3,'Biblioteca','Ubicacion de ejemplo'),
(4,'Patio central','Ubicacion de ejemplo'),
(5,'Pabellon B - Aula 201','Ubicacion de ejemplo');
COMMIT;
