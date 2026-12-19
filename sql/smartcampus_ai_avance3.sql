-- SmartCampus AI - Grupo 6 - Tercera unidad - módulo IA
-- MySQL 8.0.16+ | PHP puro | Base nueva, no modifica avance1.
-- Ejecutar una sola vez en una base nueva. No contiene DROP.
CREATE DATABASE IF NOT EXISTS smartcampus_ai_avance2
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE smartcampus_ai_avance2;

CREATE TABLE roles (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(40) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE usuarios (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  rol_id BIGINT UNSIGNED NOT NULL,
  nombre VARCHAR(120) NOT NULL,
  correo VARCHAR(160) NOT NULL UNIQUE,
  contrasena VARCHAR(255) NOT NULL,
  activo BOOLEAN NOT NULL DEFAULT TRUE,
  fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  fecha_actualizacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (rol_id) REFERENCES roles(id)
) ENGINE=InnoDB;

CREATE TABLE ubicaciones (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(120) NOT NULL UNIQUE,
  descripcion VARCHAR(250)
) ENGINE=InnoDB;

CREATE TABLE categorias (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(80) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE subcategorias (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  categoria_id BIGINT UNSIGNED NOT NULL,
  nombre VARCHAR(80) NOT NULL,
  UNIQUE (categoria_id, nombre),
  UNIQUE (categoria_id, id),
  FOREIGN KEY (categoria_id) REFERENCES categorias(id)
) ENGINE=InnoDB;

CREATE TABLE incidencias (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  usuario_id BIGINT UNSIGNED NOT NULL,
  ubicacion_id BIGINT UNSIGNED NOT NULL,
  categoria_id BIGINT UNSIGNED NOT NULL,
  subcategoria_id BIGINT UNSIGNED NULL,
  tecnico_id BIGINT UNSIGNED NULL,
  titulo VARCHAR(160) NOT NULL,
  descripcion TEXT NOT NULL,
  area_afectada VARCHAR(120) NOT NULL,
  urgencia ENUM('baja','media','alta') NOT NULL DEFAULT 'media',
  prioridad ENUM('baja','media','alta') NULL,
  estado ENUM('registrada','en_evaluacion','asignada','en_atencion','resuelta','cerrada')
    NOT NULL DEFAULT 'registrada',
  solucion TEXT NULL,
  fecha_reporte DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  fecha_actualizacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
  FOREIGN KEY (ubicacion_id) REFERENCES ubicaciones(id),
  FOREIGN KEY (categoria_id) REFERENCES categorias(id),
  FOREIGN KEY (categoria_id, subcategoria_id) REFERENCES subcategorias(categoria_id, id),
  FOREIGN KEY (tecnico_id) REFERENCES usuarios(id),
  INDEX (estado),
  INDEX (fecha_reporte),
  INDEX (tecnico_id, estado)
) ENGINE=InnoDB;

CREATE TABLE evidencias (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  incidencia_id BIGINT UNSIGNED NOT NULL,
  ruta_archivo VARCHAR(255) NOT NULL,
  tipo_archivo VARCHAR(80) NOT NULL,
  fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (incidencia_id) REFERENCES incidencias(id)
) ENGINE=InnoDB;

-- Una fila por ejecucion, sea por reglas o por IA real.
-- Entrada y salida guardan los datos originales usados en el experimento.
-- No almacenar claves API ni imagenes binarias; usar referencias protegidas
-- y hashes de los archivos usados cuando corresponda.
CREATE TABLE clasificaciones (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  incidencia_id BIGINT UNSIGNED NOT NULL,
  metodo ENUM('reglas','ia') NOT NULL,
  modalidad ENUM('reglas','texto','imagen','multimodal') NULL,
  lote CHAR(32) NULL,
  modelo VARCHAR(120) NOT NULL,
  entrada JSON NOT NULL,
  salida JSON NULL,
  configuracion JSON NOT NULL,
  tiempo_ms INT UNSIGNED NOT NULL,
  error VARCHAR(500) NULL,
  fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  supervisor_id BIGINT UNSIGNED NULL,
  decision ENUM('aceptada','corregida','descartada') NULL,
  fecha_revision DATETIME NULL,
  FOREIGN KEY (incidencia_id) REFERENCES incidencias(id),
  FOREIGN KEY (supervisor_id) REFERENCES usuarios(id),
  INDEX (incidencia_id, fecha),
  INDEX idx_clasificaciones_lote (incidencia_id, lote, id),
  CHECK ((salida IS NOT NULL AND error IS NULL) OR (salida IS NULL AND error IS NOT NULL)),
  CHECK ((supervisor_id IS NULL AND decision IS NULL AND fecha_revision IS NULL)
      OR (supervisor_id IS NOT NULL AND decision IS NOT NULL AND fecha_revision IS NOT NULL AND salida IS NOT NULL AND metodo = 'ia'))
) ENGINE=InnoDB;

CREATE TABLE historial_estados (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  incidencia_id BIGINT UNSIGNED NOT NULL,
  usuario_id BIGINT UNSIGNED NOT NULL,
  estado_anterior ENUM('registrada','en_evaluacion','asignada','en_atencion','resuelta','cerrada') NULL,
  estado_nuevo ENUM('registrada','en_evaluacion','asignada','en_atencion','resuelta','cerrada') NOT NULL,
  comentario VARCHAR(500) NULL,
  fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (incidencia_id) REFERENCES incidencias(id),
  FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
  INDEX (incidencia_id, fecha),
  INDEX idx_clasificaciones_lote (incidencia_id, lote, id),
  CHECK ((estado_anterior IS NULL AND estado_nuevo = 'registrada') OR
    (estado_anterior IS NOT NULL AND estado_anterior <> estado_nuevo))
) ENGINE=InnoDB;

-- Auditoria de cambios administrativos y de clasificacion, sin duplicar
-- los cambios de estado que ya registra historial_estados.
CREATE TABLE auditorias (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  usuario_id BIGINT UNSIGNED NOT NULL,
  accion VARCHAR(60) NOT NULL,
  tabla VARCHAR(40) NOT NULL,
  registro_id BIGINT UNSIGNED NULL,
  detalle JSON NULL,
  fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (usuario_id) REFERENCES usuarios(id),
  INDEX (tabla, registro_id),
  INDEX (fecha)
) ENGINE=InnoDB;

-- Datos de prueba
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

SHOW TABLES;

-- No se generan evidencias inexistentes ni clasificaciones de IA simuladas.
SELECT u.nombre, u.correo, r.nombre AS rol FROM usuarios u JOIN roles r ON r.id = u.rol_id;
SELECT i.id, i.titulo, c.nombre AS categoria, i.estado, i.urgencia, i.prioridad
FROM incidencias i JOIN categorias c ON c.id = i.categoria_id;
SELECT COUNT(*) AS total_clasificaciones FROM clasificaciones;
