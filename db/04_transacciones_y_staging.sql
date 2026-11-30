-- ============================================================================
-- MAY DELICIAS - GESTIÓN GASTRONÓMICA
-- Archivo: db/04_transacciones_y_staging.sql
-- Motor: PostgreSQL 15+
-- Contenido:
--   1. Bloque Transaccional de Venta ACID (concurrencia y descuento atómico)
--   2. Patrón Staging (ETL) para actualización masiva de precios de proveedor
-- Cumplimiento: ESTANDARES_Y_REGLAS_PROYECTO.md
-- ============================================================================


-- ============================================================================
-- SECCIÓN 1: BLOQUE TRANSACCIONAL DE VENTA (ACID)
-- ============================================================================
-- Regla de Arquitectura:
-- Las ventas deben garantizar atomicidad total: registro de cabecera, congelamiento
-- de precio unitario en items, descuento seguro de stock (evitando negativos por
-- concurrencia mediante "WHERE stock_actual >= cantidad") y registro del movimiento
-- con el saldo_resultante real devuelto por el motor.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1.1 IMPLEMENTACIÓN PRINCIPAL: CTEs encadenadas con RETURNING (100% SQL Puro)
-- Registra la venta de 2 unidades de 'Docena Empanadas Criollas de Carne' (ID 9).
-- Si el stock_actual es menor a 2, el UPDATE devuelve 0 filas y ninguna
-- inserción posterior se ejecuta, manteniendo la integridad total.
-- ----------------------------------------------------------------------------
BEGIN;

WITH descuento_stock AS (
    -- Paso A: Descuento atómico con bloqueo de fila y validación de stock disponible
    UPDATE productos
    SET stock_actual = stock_actual - 2.0000
    WHERE id = 9 
      AND stock_actual >= 2.0000
      AND eliminado_en IS NULL
    RETURNING id AS producto_id, stock_actual AS saldo_resultante, precio_venta
),
insercion_venta AS (
    -- Paso B: Cabecera fiscal con clave de idempotencia única y desglose ARCA (IVA 21%)
    INSERT INTO ventas (
        cliente_id,
        numero_comprobante,
        tipo_comprobante,
        condicion_iva_receptor,
        metodo_pago,
        base_imponible,
        iva_21,
        total,
        clave_idempotencia,
        observaciones,
        fecha_creacion
    )
    SELECT 
        1, -- Cliente: Mariano Gómez
        'FB-0002-00000001',
        'Factura B',
        'Consumidor Final',
        'efectivo',
        ROUND((2.0000 * ds.precio_venta) / 1.21, 2),
        (2.0000 * ds.precio_venta) - ROUND((2.0000 * ds.precio_venta) / 1.21, 2),
        (2.0000 * ds.precio_venta),
        'IDEMP-TX-20261130-0001',
        'Venta atómica procesada exitosamente mediante CTEs encadenadas',
        NOW()
    FROM descuento_stock ds
    RETURNING id AS venta_id, total
),
insercion_item AS (
    -- Paso C: Detalle congelando el precio unitario vigente al momento de la transacción
    INSERT INTO venta_items (
        venta_id,
        producto_id,
        cantidad,
        precio_unitario,
        subtotal,
        fecha_creacion
    )
    SELECT 
        iv.venta_id,
        ds.producto_id,
        2.0000,
        ds.precio_venta,
        iv.total,
        NOW()
    FROM insercion_venta iv
    CROSS JOIN descuento_stock ds
    RETURNING id
)
-- Paso D: Movimiento de auditoría append-only con el saldo_resultante exacto
INSERT INTO movimientos_stock (
    producto_id,
    tipo,
    cantidad,
    saldo_resultante,
    venta_id,
    motivo,
    fecha_creacion
)
SELECT 
    ds.producto_id,
    'salida',
    2.0000,
    ds.saldo_resultante,
    iv.venta_id,
    'Despacho por Venta Factura B FB-0002-00000001',
    NOW()
FROM descuento_stock ds
CROSS JOIN insercion_venta iv;

COMMIT;


-- ----------------------------------------------------------------------------
-- 1.2 ALTERNATIVA PROCEDURAL CON VALIDACIÓN Y ROLLBACK EXPLÍCITO (PL/pgSQL)
-- En el backend (FastAPI), este es el comportamiento del Service: si el UPDATE
-- no afecta filas (stock insuficiente), se lanza excepción y se revierte todo.
-- ----------------------------------------------------------------------------
DO $$
DECLARE
    v_producto_id   INT := 9;          -- Docena Empanadas Criollas de Carne
    v_cantidad      NUMERIC(12,4) := 2.0000;
    v_precio_unit   NUMERIC(12,2);
    v_saldo_res     NUMERIC(12,4);
    v_venta_id      INT;
    v_total         NUMERIC(12,2);
    v_base_imp      NUMERIC(12,2);
    v_iva_21        NUMERIC(12,2);
BEGIN
    -- Intentamos el descuento atómico
    UPDATE productos
    SET stock_actual = stock_actual - v_cantidad
    WHERE id = v_producto_id 
      AND stock_actual >= v_cantidad
      AND eliminado_en IS NULL
    RETURNING stock_actual, precio_venta INTO v_saldo_res, v_precio_unit;

    -- Si no hubo fila actualizada, no hay stock suficiente -> ROLLBACK automático
    IF NOT FOUND THEN
        RAISE EXCEPTION 'STOCK_INSUFICIENTE: No hay saldo suficiente para el producto ID % (solicitado: %)', 
            v_producto_id, v_cantidad;
    END IF;

    -- Cálculos monetarios y fiscales (ARCA 2026)
    v_total    := ROUND(v_cantidad * v_precio_unit, 2);
    v_base_imp := ROUND(v_total / 1.21, 2);
    v_iva_21   := v_total - v_base_imp;

    -- Registrar Venta
    INSERT INTO ventas (
        cliente_id, numero_comprobante, tipo_comprobante, condicion_iva_receptor,
        metodo_pago, base_imponible, iva_21, total, clave_idempotencia, observaciones, fecha_creacion
    ) VALUES (
        1, 'FB-0002-00000002', 'Factura B', 'Consumidor Final',
        'debito', v_base_imp, v_iva_21, v_total, 'IDEMP-TX-20261130-0002',
        'Venta atómica procesada con control PL/pgSQL', NOW()
    ) RETURNING id INTO v_venta_id;

    -- Registrar Item congelando precio
    INSERT INTO venta_items (venta_id, producto_id, cantidad, precio_unitario, subtotal, fecha_creacion)
    VALUES (v_venta_id, v_producto_id, v_cantidad, v_precio_unit, v_total, NOW());

    -- Registrar Movimiento de stock append-only
    INSERT INTO movimientos_stock (producto_id, tipo, cantidad, saldo_resultante, venta_id, motivo, fecha_creacion)
    VALUES (v_producto_id, 'salida', v_cantidad, v_saldo_res, v_venta_id, 'Despacho por Venta FB-0002-00000002', NOW());

    RAISE NOTICE 'Venta ID % registrada con éxito. Saldo restante: %', v_venta_id, v_saldo_res;
END $$;


-- ----------------------------------------------------------------------------
-- 1.3 EJEMPLO DE PRUEBA DE FALLO (ROLLBACK POR FALTA DE STOCK)
-- Al solicitar una cantidad absurda (99999 unidades), el UPDATE no encuentra filas
-- que cumplan la condición WHERE stock_actual >= 99999, abortando la transacción
-- sin generar ventas inconsistentes ni saldo negativo.
-- ----------------------------------------------------------------------------
/*
DO $$
DECLARE
    v_saldo NUMERIC(12,4);
BEGIN
    UPDATE productos
    SET stock_actual = stock_actual - 99999.0000
    WHERE id = 9 AND stock_actual >= 99999.0000
    RETURNING stock_actual INTO v_saldo;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'PRUEBA FALLO EXITOSA: Stock insuficiente, transacción abortada y revertida (ROLLBACK).';
    END IF;
END $$;
*/


-- ============================================================================
-- SECCIÓN 2: PATRÓN STAGING PARA LISTA DE PRECIOS DE PROVEEDOR
-- ============================================================================
-- Regla de Arquitectura:
-- Nunca volcar datos externos directamente sobre tablas transaccionales o maestras.
-- Se cargan crudos como TEXT en una tabla intermedia (staging), se auditan
-- anomalías y formatos, y solo los registros saneados actualizan el catálogo.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 2.1 TABLA DE STAGING (Todas las columnas TEXT para tolerar cualquier anomalía)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS staging_precios_proveedor (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    sku_crudo TEXT,
    nombre_crudo TEXT,
    costo_crudo TEXT,
    fecha_carga TEXT DEFAULT NOW()::TEXT
);

-- Limpiamos datos previos de staging para pruebas
TRUNCATE TABLE staging_precios_proveedor RESTART IDENTITY;

-- ----------------------------------------------------------------------------
-- 2.2 INSERCIÓN DE FILAS DE PRUEBA SUCIAS
-- Caso 1: Válida con formato moneda argentino ("$ 6.850,50") y espacios en SKU.
-- Caso 2: Válida con separador de miles y coma decimal ("1.350,00").
-- Caso 3: Inválida por SKU inexistente en la tabla de productos ('INS-OREGANO-999').
-- Caso 4: Inválida por texto no numérico corrupto en el costo ('SIN_COSTO').
-- ----------------------------------------------------------------------------
INSERT INTO staging_precios_proveedor (sku_crudo, nombre_crudo, costo_crudo) VALUES
('  INS-CARNE-001  ', 'Carne Picada Especial Reposición', '$ 6.850,50'),
('INS-HARINA-001 ',   'Harina de Trigo 0000 Molino',       '1.350,00'),
('INS-OREGANO-999',  'Orégano Seleccionado Fraccionado',  '$ 850,00'),
('INS-POLLO-001',    'Pechuga Pollo Deshuesada Lote B',   'SIN_COSTO');


-- ----------------------------------------------------------------------------
-- 2.3 CONSULTA DE AUDITORÍA Y CONTROL PREVIO A LA MIGRACIÓN
-- Identifica filas válidas vs. filas rechazadas detallando el motivo exacto.
-- ----------------------------------------------------------------------------
SELECT 
    s.id AS fila_staging_id,
    s.sku_crudo,
    TRIM(s.sku_crudo) AS sku_saneado,
    s.costo_crudo,
    p.nombre AS producto_en_bd,
    p.costo_unitario AS costo_actual_bd,
    -- Limpieza y normalización del costo a formato numérico estándar (1234.56)
    -- TRIM se aplica por fuera de todos los REPLACE para eliminar el espacio que deja el '$'
    TRIM(
        REPLACE(
            REPLACE(
                REPLACE(s.costo_crudo, '$', ''),
                '.', ''
            ),
            ',', '.'
        )
    ) AS costo_normalizado_texto,
    CASE
        -- Error 1: SKU no existe en la base de datos
        WHEN p.id IS NULL 
            THEN 'RECHAZADO: SKU no existe en catálogo de productos'
        -- Error 2: El costo no tiene formato numérico convertible válido
        WHEN s.costo_crudo IS NULL 
          OR TRIM(REPLACE(REPLACE(REPLACE(s.costo_crudo, '$', ''), '.', ''), ',', '.')) !~ '^[0-9]+(\.[0-9]{1,2})?$'
            THEN 'RECHAZADO: Formato de costo corrupto o no numérico'
        -- Fila apta para migrar
        ELSE 'VALIDO: Apto para actualización'
    END AS estado_auditoria
FROM staging_precios_proveedor s
LEFT JOIN productos p ON p.sku = TRIM(s.sku_crudo) AND p.eliminado_en IS NULL
ORDER BY s.id ASC;


-- ----------------------------------------------------------------------------
-- 2.4 BLOQUE DE MIGRACIÓN CONTROLADA (ACID)
-- Actualiza únicamente los productos válidos, sanitizando strings y convirtiendo
-- a NUMERIC(12,2).
-- ----------------------------------------------------------------------------
BEGIN;

WITH registros_validados AS (
    SELECT 
        TRIM(s.sku_crudo) AS sku_limpio,
        TRIM(
            REPLACE(
                REPLACE(
                    REPLACE(s.costo_crudo, '$', ''),
                    '.', ''
                ),
                ',', '.'
            )
        )::NUMERIC(12,2) AS nuevo_costo
    FROM staging_precios_proveedor s
    INNER JOIN productos p ON p.sku = TRIM(s.sku_crudo) AND p.eliminado_en IS NULL
    WHERE s.costo_crudo IS NOT NULL
      AND TRIM(REPLACE(REPLACE(REPLACE(s.costo_crudo, '$', ''), '.', ''), ',', '.')) ~ '^[0-9]+(\.[0-9]{1,2})?$'
)
UPDATE productos p
SET costo_unitario = rv.nuevo_costo
FROM registros_validados rv
WHERE p.sku = rv.sku_limpio;

-- Opcional de trazabilidad: vaciar o archivar staging tras actualización exitosa
-- TRUNCATE TABLE staging_precios_proveedor;

COMMIT;


-- ----------------------------------------------------------------------------
-- 2.5 VERIFICACIÓN POST-ACTUALIZACIÓN
-- Permite constatar los nuevos costos aplicados a los productos impactados.
-- ----------------------------------------------------------------------------
SELECT 
    p.sku, 
    p.nombre, 
    p.tipo, 
    p.costo_unitario, 
    p.precio_venta
FROM productos p
WHERE p.sku IN ('INS-CARNE-001', 'INS-HARINA-001', 'INS-POLLO-001', 'INS-OREGANO-999')
ORDER BY p.sku ASC;
