-- ============================================================================
-- MAY DELICIAS - SISTEMA DE GESTIÓN GASTRONÓMICA
-- Archivo: db/01_schema.sql
-- Motor: PostgreSQL 15+
-- Referencia: docs/SCHEMA.md
-- Paradigma: Single-tenant, 3FN (con congelamiento histórico en venta_items),
--            Soft Delete en maestras, Append-Only en transaccionales,
--            NUMERIC estricto (sin FLOAT) y TIMESTAMPTZ para auditoría.
-- ============================================================================

BEGIN;

-- ============================================================================
-- 1. TABLAS MAESTRAS (Soft Delete vía eliminado_en)
-- ============================================================================

-- 1.1 categorias
CREATE TABLE IF NOT EXISTS categorias (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    eliminado_en TIMESTAMPTZ NULL
);

-- 1.2 proveedores
CREATE TABLE IF NOT EXISTS proveedores (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre VARCHAR(150) NOT NULL,
    contacto VARCHAR(100) NULL,
    rubro VARCHAR(100) NULL,
    notas TEXT NULL,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    eliminado_en TIMESTAMPTZ NULL
);

-- 1.3 insumos
CREATE TABLE IF NOT EXISTS insumos (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    external_id VARCHAR(100) NULL UNIQUE,
    nombre VARCHAR(150) NOT NULL,
    unidad_medida VARCHAR(20) NOT NULL,
    proveedor_habitual_id INT NULL REFERENCES proveedores(id) ON DELETE RESTRICT,
    costo_reposicion NUMERIC(12,2) NOT NULL CHECK (costo_reposicion >= 0),
    creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    eliminado_en TIMESTAMPTZ NULL
);

-- 1.4 productos
CREATE TABLE IF NOT EXISTS productos (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku VARCHAR(50) NOT NULL UNIQUE,
    nombre VARCHAR(150) NOT NULL,
    categoria_id INT NOT NULL REFERENCES categorias(id) ON DELETE RESTRICT,
    precio_venta NUMERIC(12,2) NOT NULL CHECK (precio_venta >= 0),
    costo_unitario_manual NUMERIC(12,2) NULL CHECK (costo_unitario_manual >= 0),
    rinde_unidades NUMERIC(12,4) NULL CHECK (rinde_unidades > 0),
    controla_stock BOOLEAN NOT NULL DEFAULT FALSE,
    stock_actual NUMERIC(12,4) NOT NULL DEFAULT 0 CHECK (stock_actual >= 0),
    creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    eliminado_en TIMESTAMPTZ NULL
);

-- 1.5 receta_insumos (Relación N:M Progresiva: Nivel 1 sin cantidad, Nivel 2 con merma)
CREATE TABLE IF NOT EXISTS receta_insumos (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    producto_id INT NOT NULL REFERENCES productos(id) ON DELETE RESTRICT,
    insumo_id INT NOT NULL REFERENCES insumos(id) ON DELETE RESTRICT,
    cantidad_tanda NUMERIC(12,4) NULL CHECK (cantidad_tanda > 0),
    merma_pct NUMERIC(5,2) NOT NULL DEFAULT 0 CHECK (merma_pct >= 0 AND merma_pct < 100),
    creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_receta_insumos_producto_insumo UNIQUE (producto_id, insumo_id)
);

-- 1.6 clientes
CREATE TABLE IF NOT EXISTS clientes (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre VARCHAR(150) NOT NULL,
    whatsapp VARCHAR(30) NULL,
    notas TEXT NULL,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    eliminado_en TIMESTAMPTZ NULL
);

-- ============================================================================
-- 2. TABLAS TRANSACCIONALES E HISTÓRICAS (Append-Only / Inmutables)
-- ============================================================================

-- 2.1 ventas (Pedidos y Ventas, TICKET_X por defecto y preparación ARCA)
CREATE TABLE IF NOT EXISTS ventas (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    clave_idempotencia VARCHAR(100) NOT NULL UNIQUE,
    cliente_id INT NULL REFERENCES clientes(id) ON DELETE RESTRICT,
    cliente_ocasional_nombre VARCHAR(150) NULL,
    canal_origen VARCHAR(30) NOT NULL DEFAULT 'WHATSAPP'
        CHECK (canal_origen IN ('WHATSAPP', 'MESSENGER', 'MOSTRADOR')),
    fecha_entrega TIMESTAMPTZ NULL,
    estado_pedido VARCHAR(20) NOT NULL DEFAULT 'PENDIENTE'
        CHECK (estado_pedido IN ('PENDIENTE', 'ENTREGADO', 'CANCELADO')),
    estado_pago VARCHAR(20) NOT NULL DEFAULT 'PENDIENTE'
        CHECK (estado_pago IN ('PENDIENTE', 'SENA', 'PAGADO')),
    medio_pago VARCHAR(30) NULL
        CHECK (medio_pago IN ('EFECTIVO', 'MERCADO_PAGO', 'CUENTA_DNI', 'TRANSFERENCIA')),
    monto_sena NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (monto_sena >= 0),
    tipo_comprobante VARCHAR(20) NOT NULL DEFAULT 'TICKET_X'
        CHECK (tipo_comprobante IN ('TICKET_X', 'FACTURA_C', 'FACTURA_B', 'FACTURA_A')),
    base_imponible NUMERIC(12,2) NOT NULL CHECK (base_imponible >= 0),
    iva_21 NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (iva_21 >= 0),
    total NUMERIC(12,2) NOT NULL CHECK (total >= 0),
    observaciones TEXT NULL,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2.2 venta_items (Congelamiento histórico de precio_unitario y costo_unitario)
CREATE TABLE IF NOT EXISTS venta_items (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    venta_id INT NOT NULL REFERENCES ventas(id) ON DELETE RESTRICT,
    producto_id INT NOT NULL REFERENCES productos(id) ON DELETE RESTRICT,
    cantidad NUMERIC(12,4) NOT NULL CHECK (cantidad > 0),
    precio_unitario NUMERIC(12,2) NOT NULL CHECK (precio_unitario >= 0),
    costo_unitario NUMERIC(12,2) NOT NULL CHECK (costo_unitario >= 0)
);

-- 2.3 notas_credito (Anulaciones compensatorias inmutables)
CREATE TABLE IF NOT EXISTS notas_credito (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    venta_id INT NOT NULL REFERENCES ventas(id) ON DELETE RESTRICT,
    monto NUMERIC(12,2) NOT NULL CHECK (monto > 0),
    motivo TEXT NOT NULL,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2.4 movimientos_stock (Kardex inmutable)
CREATE TABLE IF NOT EXISTS movimientos_stock (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    producto_id INT NOT NULL REFERENCES productos(id) ON DELETE RESTRICT,
    tipo VARCHAR(20) NOT NULL CHECK (tipo IN ('ENTRADA', 'SALIDA', 'AJUSTE')),
    cantidad NUMERIC(12,4) NOT NULL CHECK (cantidad <> 0),
    venta_id INT NULL REFERENCES ventas(id) ON DELETE RESTRICT,
    observaciones TEXT NULL,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2.5 compras (Registro simple de egresos por insumos)
CREATE TABLE IF NOT EXISTS compras (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    fecha DATE NOT NULL DEFAULT CURRENT_DATE,
    proveedor_id INT NULL REFERENCES proveedores(id) ON DELETE RESTRICT,
    descripcion TEXT NOT NULL,
    monto_total NUMERIC(12,2) NOT NULL CHECK (monto_total > 0),
    medio_pago VARCHAR(30) NOT NULL
        CHECK (medio_pago IN ('EFECTIVO', 'MERCADO_PAGO', 'CUENTA_DNI', 'TRANSFERENCIA')),
    creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2.6 historial_precios_insumo (Trazabilidad cronológica por proveedor)
CREATE TABLE IF NOT EXISTS historial_precios_insumo (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    insumo_id INT NOT NULL REFERENCES insumos(id) ON DELETE RESTRICT,
    proveedor_id INT NULL REFERENCES proveedores(id) ON DELETE RESTRICT,
    compra_id INT NULL REFERENCES compras(id) ON DELETE RESTRICT,
    precio_unitario NUMERIC(12,2) NOT NULL CHECK (precio_unitario >= 0),
    registrado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- 3. TABLAS DE CONFIGURACIÓN Y SOPORTE ETL
-- ============================================================================

-- 3.1 configuracion_marca (Registro único garantizado por CHECK id = 1)
CREATE TABLE IF NOT EXISTS configuracion_marca (
    id INT PRIMARY KEY CHECK (id = 1),
    nombre_negocio VARCHAR(150) NOT NULL,
    logo_url TEXT NULL,
    horarios JSONB NOT NULL DEFAULT '{}'::jsonb,
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3.2 plantillas_whatsapp (Soft Delete)
CREATE TABLE IF NOT EXISTS plantillas_whatsapp (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    evento VARCHAR(50) NOT NULL
        CHECK (evento IN ('CONFIRMACION', 'LISTO', 'SENA', 'OTRO')),
    contenido TEXT NOT NULL,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    eliminado_en TIMESTAMPTZ NULL
);

-- 3.3 staging_precios_proveedor (Tabla auxiliar ETL en VARCHAR)
CREATE TABLE IF NOT EXISTS staging_precios_proveedor (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    external_id_raw VARCHAR(100) NULL,
    nombre_raw VARCHAR(255) NULL,
    precio_raw VARCHAR(50) NULL,
    proveedor_raw VARCHAR(150) NULL,
    cargado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================================
-- 4. ÍNDICES PARCIALES (SOFT DELETE) E ÍNDICES COMPUESTOS DE REPORTES
-- ============================================================================

-- Índices parciales para consultas rápidas de registros activos
CREATE INDEX IF NOT EXISTS idx_productos_activos
    ON productos (categoria_id) WHERE eliminado_en IS NULL;
CREATE INDEX IF NOT EXISTS idx_insumos_activos
    ON insumos (proveedor_habitual_id) WHERE eliminado_en IS NULL;
CREATE INDEX IF NOT EXISTS idx_clientes_activos
    ON clientes (nombre) WHERE eliminado_en IS NULL;
CREATE INDEX IF NOT EXISTS idx_proveedores_activos
    ON proveedores (nombre) WHERE eliminado_en IS NULL;

-- Índices compuestos y de claves foráneas para tablero, pedidos e historial
CREATE INDEX IF NOT EXISTS idx_ventas_fecha_estados
    ON ventas (creado_en DESC, estado_pedido, estado_pago);
CREATE INDEX IF NOT EXISTS idx_ventas_cliente
    ON ventas (cliente_id);
CREATE INDEX IF NOT EXISTS idx_venta_items_venta
    ON venta_items (venta_id);
CREATE INDEX IF NOT EXISTS idx_venta_items_producto
    ON venta_items (producto_id);
CREATE INDEX IF NOT EXISTS idx_compras_fecha_proveedor
    ON compras (fecha DESC, proveedor_id);
CREATE INDEX IF NOT EXISTS idx_historial_precios_insumo_fecha
    ON historial_precios_insumo (insumo_id, registrado_en DESC);
CREATE INDEX IF NOT EXISTS idx_movimientos_stock_producto_fecha
    ON movimientos_stock (producto_id, creado_en DESC);

COMMIT;
