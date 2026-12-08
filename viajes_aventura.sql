-- VIAJES AVENTURA - ESQUEMA PARA IMPORTAR EN PHPMYADMIN
-- Destino: MySQL 8.0.16+ o MariaDB 10.2.7+ con motor InnoDB.
-- Codificacion del archivo: UTF-8.
-- Crea la base y seis tablas. No borra datos ni incluye cuentas predeterminadas.
-- Importar preferentemente en una base nueva: IF NOT EXISTS no migra tablas antiguas.
--
-- IMPORTANTE: el proyecto Python entregado usa SQLite.
-- Este archivo no cambia su conexion ni convierte automaticamente los DAO a MySQL.
-- En la adaptacion Python se deberan usar parametros %s, conexiones MySQL,
-- transacciones InnoDB y SELECT ... FOR UPDATE sobre paquete antes de reservar.
-- La disponibilidad sigue siendo cupos_totales menos la cantidad de reservas.
-- No se incluye un contador de cupos duplicado ni reservas de varias plazas.

SET NAMES utf8mb4;

CREATE DATABASE IF NOT EXISTS viajes_aventura
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE viajes_aventura;

CREATE TABLE IF NOT EXISTS usuario (
    id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    nombre VARCHAR(120) NOT NULL,
    correo VARCHAR(254) NOT NULL,
    hash_clave VARBINARY(32) NOT NULL,
    sal VARBINARY(16) NOT NULL,
    iteraciones INT UNSIGNED NOT NULL,
    rol ENUM('cliente', 'administrador') NOT NULL DEFAULT 'cliente',
    fallos INT UNSIGNED NOT NULL DEFAULT 0,
    bloqueo_hasta BIGINT UNSIGNED NOT NULL DEFAULT 0,
    -- UNIQUE admite varios NULL para clientes, pero solo un 1 para administrador.
    administrador_unico TINYINT GENERATED ALWAYS AS
        (CASE WHEN rol = 'administrador' THEN 1 ELSE NULL END) STORED,
    PRIMARY KEY (id),
    UNIQUE KEY uq_usuario_correo (correo),
    UNIQUE KEY uq_un_administrador (administrador_unico),
    CONSTRAINT ck_usuario_iteraciones CHECK (iteraciones >= 600000),
    CONSTRAINT ck_usuario_nombre CHECK (CHAR_LENGTH(TRIM(nombre)) >= 2),
    CONSTRAINT ck_usuario_hash CHECK (OCTET_LENGTH(hash_clave) = 32),
    CONSTRAINT ck_usuario_sal CHECK (OCTET_LENGTH(sal) = 16)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS sesion (
    -- Resumen SHA-256 hexadecimal del token; no contiene el token original.
    id CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    usuario_id INT UNSIGNED NOT NULL,
    activa TINYINT UNSIGNED NOT NULL DEFAULT 1,
    vence BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (id),
    KEY idx_sesion_usuario (usuario_id),
    CONSTRAINT fk_sesion_usuario FOREIGN KEY (usuario_id)
        REFERENCES usuario(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT ck_sesion_activa CHECK (activa IN (0, 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS destino (
    id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    nombre VARCHAR(120) NOT NULL,
    ubicacion VARCHAR(120) NOT NULL,
    -- Se mantienen los centavos enteros del proyecto; 2700000 equivale a 27000 CLP.
    costo_centavos BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT ck_destino_nombre CHECK (CHAR_LENGTH(TRIM(nombre)) >= 1),
    CONSTRAINT ck_destino_ubicacion CHECK (CHAR_LENGTH(TRIM(ubicacion)) >= 1),
    CONSTRAINT ck_destino_costo CHECK (costo_centavos <= 100000000000)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS paquete (
    id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    fecha_inicio DATE NOT NULL,
    fecha_termino DATE NOT NULL,
    cupos_totales INT UNSIGNED NOT NULL,
    PRIMARY KEY (id),
    KEY idx_paquete_fecha (fecha_inicio, id),
    CONSTRAINT ck_paquete_fechas CHECK (fecha_termino > fecha_inicio),
    CONSTRAINT ck_paquete_cupos CHECK (cupos_totales BETWEEN 1 AND 1000000)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS detalle_paquete (
    paquete_id INT UNSIGNED NOT NULL,
    destino_id INT UNSIGNED NOT NULL,
    orden INT UNSIGNED NOT NULL,
    nombre_acordado VARCHAR(120) NOT NULL,
    ubicacion_acordada VARCHAR(120) NOT NULL,
    costo_centavos BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (paquete_id, destino_id),
    UNIQUE KEY uq_detalle_orden (paquete_id, orden),
    KEY idx_detalle_destino (destino_id),
    CONSTRAINT fk_detalle_paquete FOREIGN KEY (paquete_id)
        REFERENCES paquete(id) ON DELETE CASCADE ON UPDATE RESTRICT,
    CONSTRAINT fk_detalle_destino FOREIGN KEY (destino_id)
        REFERENCES destino(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT ck_detalle_orden CHECK (orden BETWEEN 1 AND 50),
    CONSTRAINT ck_detalle_nombre CHECK (CHAR_LENGTH(TRIM(nombre_acordado)) >= 1),
    CONSTRAINT ck_detalle_ubicacion CHECK (CHAR_LENGTH(TRIM(ubicacion_acordada)) >= 1),
    CONSTRAINT ck_detalle_costo CHECK (costo_centavos <= 100000000000)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS reserva (
    id INT UNSIGNED NOT NULL AUTO_INCREMENT,
    cliente_id INT UNSIGNED NOT NULL,
    paquete_id INT UNSIGNED NOT NULL,
    -- Fecha/hora de registro en UTC; el adaptador convierte datetime a este tipo.
    fecha_registro DATETIME(6) NOT NULL,
    importe_centavos BIGINT UNSIGNED NOT NULL,
    inicio_contratado DATE NOT NULL,
    termino_contratado DATE NOT NULL,
    PRIMARY KEY (id),
    KEY reservas_por_paquete (paquete_id),
    KEY reservas_por_cliente (cliente_id, id),
    CONSTRAINT fk_reserva_cliente FOREIGN KEY (cliente_id)
        REFERENCES usuario(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT fk_reserva_paquete FOREIGN KEY (paquete_id)
        REFERENCES paquete(id) ON DELETE RESTRICT ON UPDATE RESTRICT,
    CONSTRAINT ck_reserva_fechas CHECK (termino_contratado > inicio_contratado),
    CONSTRAINT ck_reserva_importe CHECK (importe_centavos <= 5000000000000)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- No se crean usuarios MySQL ni se modifican los permisos del servidor.
-- Las cuentas de la aplicacion se crean con contrasenas derivadas por Python,
-- nunca con contrasenas legibles ingresadas mediante INSERT manual.
--
-- Reglas que debe conservar el adaptador MySQL de los servicios:
-- 1. Normalizar correo, validar datos y asignar cliente al autorregistro.
-- 2. Crear paquete y al menos dos detalles distintos en una misma transaccion.
-- 3. Antes de reservar: START TRANSACTION; bloquear el paquete con FOR UPDATE;
--    contar reservas en una lectura actual, validar fecha y cupo; INSERT; COMMIT.
--    Ante cualquier error: ROLLBACK. Todas las reservas deben seguir ese flujo.
-- 4. Verificar que el titular es cliente y pertenece a la sesion autenticada.
-- 5. Con reservas existentes: impedir cambios de condiciones y permitir solo
--    aumentos de cupos. Las claves foraneas impiden borrar el historial asociado.

SHOW TABLES;
