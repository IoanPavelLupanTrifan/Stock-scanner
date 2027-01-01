SET NAMES utf8mb4;

CREATE TABLE categorias (
  id      INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nombre  VARCHAR(60) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE proveedores (
  id      INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nombre  VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE productos (
  id            INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  codigo_ean    CHAR(13)      NOT NULL UNIQUE,
  nombre        VARCHAR(120)  NOT NULL,
  marca         VARCHAR(60)   NOT NULL,
  categoria_id  INT UNSIGNED  NOT NULL,
  proveedor_id  INT UNSIGNED  NOT NULL,
  unidad        ENUM('ud','kg','l','pack') NOT NULL,
  precio_coste  DECIMAL(8,2)  NOT NULL,
  precio_venta  DECIMAL(8,2)  NOT NULL,
  iva           TINYINT UNSIGNED NOT NULL,
  stock_minimo  INT UNSIGNED  NOT NULL DEFAULT 0,
  actualizado   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (categoria_id) REFERENCES categorias(id),
  FOREIGN KEY (proveedor_id) REFERENCES proveedores(id),
  CHECK (precio_coste > 0),
  CHECK (precio_venta >= precio_coste),
  CHECK (iva IN (4, 10, 21))
) ENGINE=InnoDB;

-- Existencias por producto, ubicación y caducidad
CREATE TABLE stock (
  id               INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  producto_id      INT UNSIGNED NOT NULL,
  ubicacion        VARCHAR(20)  NOT NULL,
  fecha_caducidad  DATE         NULL,
  -- MySQL permite varios NULL en un UNIQUE; esta columna lo evita
  caducidad_clave  DATE AS (IFNULL(fecha_caducidad, '9999-12-31')) STORED,
  cantidad         INT UNSIGNED NOT NULL DEFAULT 0,
  UNIQUE KEY uq_lote (producto_id, ubicacion, caducidad_clave),
  FOREIGN KEY (producto_id) REFERENCES productos(id)
) ENGINE=InnoDB;

-- Un registro por cada fichero escaneado
CREATE TABLE importaciones (
  id             INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  fichero        VARCHAR(255) NOT NULL,
  hash_sha256    CHAR(64)     NOT NULL,
  fecha          DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
  filas_total    INT UNSIGNED NOT NULL DEFAULT 0,
  filas_validas  INT UNSIGNED NOT NULL DEFAULT 0,
  filas_error    INT UNSIGNED NOT NULL DEFAULT 0,
  estado         ENUM('escaneado','guardado','rechazado') NOT NULL DEFAULT 'escaneado',
  KEY idx_hash (hash_sha256)
) ENGINE=InnoDB;

CREATE TABLE errores_importacion (
  id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  importacion_id  INT UNSIGNED NOT NULL,
  linea           INT UNSIGNED NOT NULL,
  campo           VARCHAR(40)  NULL,
  mensaje         VARCHAR(255) NOT NULL,
  fila_original   TEXT         NOT NULL,
  FOREIGN KEY (importacion_id) REFERENCES importaciones(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Historial: qué importación cambió cada lote
CREATE TABLE movimientos_stock (
  id              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  stock_id        INT UNSIGNED NOT NULL,
  importacion_id  INT UNSIGNED NOT NULL,
  cantidad_antes  INT UNSIGNED NOT NULL,
  cantidad_nueva  INT UNSIGNED NOT NULL,
  fecha           DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (stock_id) REFERENCES stock(id),
  FOREIGN KEY (importacion_id) REFERENCES importaciones(id)
) ENGINE=InnoDB;

CREATE VIEW v_stock_bajo AS
SELECT p.codigo_ean, p.nombre, COALESCE(SUM(s.cantidad),0) AS stock_total, p.stock_minimo
FROM productos p LEFT JOIN stock s ON s.producto_id = p.id
GROUP BY p.id
HAVING stock_total < p.stock_minimo;

INSERT INTO categorias (nombre) VALUES
('Lácteos'),('Bebidas'),('Conservas'),('Panadería'),('Frutas y verduras'),
('Carnes'),('Congelados'),('Despensa'),('Limpieza'),('Higiene');
