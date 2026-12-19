-- SOLO entorno académico aislado. Base vacía con esquema_u3.sql.
-- Incluye cuentas demo con contraseña común: nunca usar en producción.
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

-- Contrasena de demostracion para todas las cuentas: Campus12345
-- Hash bcrypt compatible con password_verify() de PHP.
SET @clave = '$2y$12$8Q6Am/SfjLk.86jxJDZKluPcUhbUZdWYd6iLeultc/UMttX22o8DC';
INSERT INTO usuarios (id, rol_id, nombre, correo, contrasena) VALUES
(1,1,'Lucia Torres','estudiante@campus.test',@clave),
(2,2,'Marco Ruiz','docente@campus.test',@clave),
(3,3,'Ana Rojas','administrativo@campus.test',@clave),
(4,4,'Luis Perez','tecnico@campus.test',@clave),
(5,4,'Carlos Vega','tecnico2@campus.test',@clave),
(6,5,'Elena Salas','supervisor@campus.test',@clave),
(7,6,'Diego Ramos','admin@campus.test',@clave);

INSERT INTO incidencias (id, usuario_id, ubicacion_id, categoria_id, titulo, descripcion, area_afectada, urgencia) VALUES
(1,1,1,1,'Luminaria apagada','Una luminaria del aula no enciende durante las clases.','Techo del aula','media'),
(2,2,2,2,'Proyector sin imagen','El proyector enciende, pero no muestra la imagen de la computadora.','Zona de exposicion','alta'),
(3,3,3,3,'Silla deteriorada','Una silla tiene el respaldo flojo y requiere una revision.','Sala de lectura','baja');

INSERT INTO historial_estados (incidencia_id, usuario_id, estado_anterior, estado_nuevo, fecha)
SELECT id, usuario_id, NULL, 'registrada', fecha_reporte FROM incidencias WHERE id IN (1,2,3);
COMMIT;
