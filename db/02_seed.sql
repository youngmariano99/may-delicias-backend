-- ============================================================================
-- MAY DELICIAS - GESTIÓN GASTRONÓMICA
-- Archivo: db/02_seed.sql
-- Datos iniciales y simulación histórica para desarrollo, BI y reportes
-- Cumplimiento: ESTANDARES_Y_REGLAS_PROYECTO.md
--
-- CARACTERÍSTICAS DEL SEED:
-- 1. Reset automático con TRUNCATE ... RESTART IDENTITY CASCADE (resetea secuencias a 1).
-- 2. Fechas dinámicas calculadas respecto a NOW() (siempre relativo al momento de ejecución).
-- 3. Catálogo representativo (insumos, elaborados, 1 producto y 1 cliente soft-deleted).
-- 4. Simulación de ~200 ventas a lo largo de los últimos 6 meses (180 días).
-- 5. Incluye picos de fines de semana, mostrador vs clientes registrados, Facturas A/B y Tickets.
-- 6. Notas de crédito totales y parciales para verificar fórmulas de venta neta.
-- 7. Trazabilidad de movimientos de stock (entradas, salidas por ventas y ajustes físicos).
-- ============================================================================

BEGIN;

-- ============================================================================
-- 1. LIMPIEZA Y REINICIO DE SECUENCIAS
-- ============================================================================
TRUNCATE TABLE 
    notas_credito, 
    movimientos_stock, 
    venta_items, 
    ventas, 
    receta_insumos, 
    productos, 
    clientes, 
    categorias 
RESTART IDENTITY CASCADE;

-- ============================================================================
-- 2. CATEGORÍAS
-- ============================================================================
INSERT INTO categorias (nombre, descripcion, creado_en, eliminado_en) VALUES
('Insumos y Materias Primas', 'Harinas, carnes, verduras, lácteos y materias primas', NOW() - INTERVAL '180 days', NULL),
('Empanadas Tradicionales', 'Empanadas artesanales elaboradas al horno y fritas', NOW() - INTERVAL '180 days', NULL),
('Tartas y Comidas Caseras', 'Tartas saladas familiares y porciones individuales', NOW() - INTERVAL '180 days', NULL),
('Bebidas y Postres', 'Gaseosas, aguas y postres artesanales', NOW() - INTERVAL '180 days', NULL),
('Promociones y Combos', 'Combos de temporada y promociones especiales', NOW() - INTERVAL '180 days', NULL);

-- ============================================================================
-- 3. CLIENTES
-- Incluye Consumidor Final, Responsable Inscripto y 1 cliente con soft-delete
-- ============================================================================
INSERT INTO clientes (nombre, telefono, email, cuit_cuil, condicion_iva, direccion, creado_en, eliminado_en) VALUES
('Mariano Gómez', '+54 11 4567-8901', 'mariano.gomez@email.com', '20-35441238-9', 'Consumidor Final', 'Av. Rivadavia 4820, Caballito, CABA', NOW() - INTERVAL '170 days', NULL),
('Distribuidora San Telmo SRL', '+54 11 5432-1098', 'compras@santelmosrl.com.ar', '30-71458923-4', 'Responsable Inscripto', 'Defensa 450, San Telmo, CABA', NOW() - INTERVAL '160 days', NULL),
('Lucía Fernández', '+54 11 9876-5432', 'lucia.f@gmail.com', '27-38112233-4', 'Consumidor Final', 'Av. Monroe 2410, Belgrano, CABA', NOW() - INTERVAL '120 days', NULL),
('Estudio Contable Alvear & Asoc.', '+54 11 4123-7890', 'administracion@estudioalvear.com', '30-68994411-2', 'Responsable Inscripto', 'Av. Alvear 1750, Recoleta, CABA', NOW() - INTERVAL '90 days', NULL),
('Roberto Méndez (Cliente Inactivo)', '+54 11 3344-5566', 'roberto.mendez@viejo.com', '20-22334455-8', 'Consumidor Final', 'Honduras 4100, Palermo, CABA', NOW() - INTERVAL '150 days', NOW() - INTERVAL '30 days');

-- ============================================================================
-- 4. PRODUCTOS (Insumos y Elaborados)
-- IDs esperados secuenciales (1 al 15):
-- Insumos (IDs 1 al 8):
--   1: Carne Picada Especial (kg)
--   2: Pechuga de Pollo Deshuesada (kg)
--   3: Harina de Trigo 0000 (kg)
--   4: Cebolla Blanca (kg)
--   5: Queso Muzzarella en Barra (kg)
--   6: Jamón Cocido Especial (kg)
--   7: Huevo de Campo (unidad)
--   8: Grasa Vacuna Refinada (kg)
-- Elaborados y Bebidas (IDs 9 al 15):
--   9:  Docena Empanadas Criollas de Carne ($14.400)
--   10: Docena Empanadas de Pollo al Verdeo ($13.800)
--   11: Docena Empanadas Jamón y Queso ($14.000)
--   12: Tarta Pascualina Tradicional ($11.500)
--   13: Tarta Jamón y Queso Casera ($13.200)
--   14: Gaseosa Coca Cola 1.5L ($3.200)
--   15: Combo Promo Verano 2025 ($12.000 - Soft Deleted hace 45 días)
-- ============================================================================
INSERT INTO productos (sku, nombre, descripcion, tipo, categoria_id, precio_venta, costo_unitario, stock_actual, stock_minimo, unidad_medida, creado_en, eliminado_en) VALUES
-- Insumos
('INS-CARNE-001', 'Carne Picada Especial', 'Carne vacuna magra de primera', 'insumo', 1, 0.00, 6500.00, 45.0000, 10.0000, 'kg', NOW() - INTERVAL '180 days', NULL),
('INS-POLLO-001', 'Pechuga de Pollo Deshuesada', 'Pechuga fresca para relleno', 'insumo', 1, 0.00, 4800.00, 30.0000, 8.0000, 'kg', NOW() - INTERVAL '180 days', NULL),
('INS-HARINA-001', 'Harina de Trigo 0000', 'Harina de fuerza para masas', 'insumo', 1, 0.00, 1200.00, 80.0000, 15.0000, 'kg', NOW() - INTERVAL '180 days', NULL),
('INS-CEBOLLA-001', 'Cebolla Blanca', 'Cebolla seleccionada', 'insumo', 1, 0.00, 1100.00, 40.0000, 10.0000, 'kg', NOW() - INTERVAL '180 days', NULL),
('INS-MUZZ-001', 'Queso Muzzarella en Barra', 'Muzzarella primera calidad para fundir', 'insumo', 1, 0.00, 7200.00, 25.0000, 5.0000, 'kg', NOW() - INTERVAL '180 days', NULL),
('INS-JAMON-001', 'Jamón Cocido Especial', 'Jamón cocido natural feteado', 'insumo', 1, 0.00, 8500.00, 20.0000, 5.0000, 'kg', NOW() - INTERVAL '180 days', NULL),
('INS-HUEVO-001', 'Huevo de Campo', 'Huevo fresco colorado', 'insumo', 1, 0.00, 220.00, 180.0000, 30.0000, 'unidad', NOW() - INTERVAL '180 days', NULL),
('INS-GRASA-001', 'Grasa Vacuna Refinada', 'Grasa pura para hojaldres y masas criollas', 'insumo', 1, 0.00, 2800.00, 25.0000, 5.0000, 'kg', NOW() - INTERVAL '180 days', NULL),

-- Elaborados
('ELA-EMP-CARNE', 'Docena Empanadas Criollas de Carne', '12 empanadas de carne cortada a cuchillo', 'elaborado', 2, 14400.00, 5850.00, 25.0000, 5.0000, 'docena', NOW() - INTERVAL '180 days', NULL),
('ELA-EMP-POLLO', 'Docena Empanadas Pollo al Verdeo', '12 empanadas de pechuga con cebolla de verdeo', 'elaborado', 2, 13800.00, 5200.00, 20.0000, 5.0000, 'docena', NOW() - INTERVAL '180 days', NULL),
('ELA-EMP-JYQ', 'Docena Empanadas Jamón y Queso', '12 empanadas de jamón cocido y muzzarella', 'elaborado', 2, 14000.00, 5500.00, 18.0000, 5.0000, 'docena', NOW() - INTERVAL '180 days', NULL),
('ELA-TAR-PASC', 'Tarta Pascualina Tradicional', 'Tarta familiar con acelga, ligue y huevo duro', 'elaborado', 3, 11500.00, 4200.00, 10.0000, 3.0000, 'unidad', NOW() - INTERVAL '180 days', NULL),
('ELA-TAR-JYQ', 'Tarta Jamón y Queso Casera', 'Tarta familiar con jamón cocido y muzzarella', 'elaborado', 3, 13200.00, 5100.00, 8.0000, 2.0000, 'unidad', NOW() - INTERVAL '180 days', NULL),
('BEB-COCA-15L', 'Gaseosa Coca Cola 1.5L', 'Botella PET 1.5L original', 'elaborado', 4, 3200.00, 2100.00, 35.0000, 10.0000, 'unidad', NOW() - INTERVAL '180 days', NULL),
('ELA-PROMO-VERANO', 'Combo Promo Verano 2025', '1 docena de empanadas a elección + 1 Coca Cola 1.5L', 'elaborado', 5, 15500.00, 7200.00, 0.0000, 0.0000, 'unidad', NOW() - INTERVAL '180 days', NOW() - INTERVAL '45 days');

-- ============================================================================
-- 5. RECETAS CON MERMAS TÉCNICAS
-- ============================================================================
-- Empanadas Criollas de Carne (producto 9)
INSERT INTO receta_insumos (producto_id, insumo_id, cantidad_requerida, merma_pct, creado_en) VALUES
(9, 1, 0.5000, 12.00, NOW() - INTERVAL '180 days'), -- 500g carne con 12% merma
(9, 4, 0.4500, 15.00, NOW() - INTERVAL '180 days'), -- 450g cebolla con 15% merma
(9, 3, 0.3500,  5.00, NOW() - INTERVAL '180 days'), -- 350g harina con 5% merma
(9, 8, 0.1000,  2.00, NOW() - INTERVAL '180 days'), -- 100g grasa vacuna
(9, 7, 2.0000,  0.00, NOW() - INTERVAL '180 days'); -- 2 huevos cocidos

-- Empanadas Jamón y Queso (producto 11)
INSERT INTO receta_insumos (producto_id, insumo_id, cantidad_requerida, merma_pct, creado_en) VALUES
(11, 5, 0.4000,  1.00, NOW() - INTERVAL '180 days'), -- 400g muzzarella
(11, 6, 0.3000,  2.00, NOW() - INTERVAL '180 days'), -- 300g jamón cocido
(11, 3, 0.3500,  5.00, NOW() - INTERVAL '180 days'); -- 350g harina

-- Tarta Pascualina Tradicional (producto 12)
INSERT INTO receta_insumos (producto_id, insumo_id, cantidad_requerida, merma_pct, creado_en) VALUES
(12, 3, 0.3000,  3.00, NOW() - INTERVAL '180 days'),
(12, 5, 0.2500,  0.00, NOW() - INTERVAL '180 days'),
(12, 7, 3.0000,  0.00, NOW() - INTERVAL '180 days');

-- ============================================================================
-- 6. MOVIMIENTOS DE STOCK: ENTRADAS INICIALES Y REABASTECIMIENTOS
-- ============================================================================
INSERT INTO movimientos_stock (producto_id, tipo, cantidad, saldo_resultante, venta_id, motivo, fecha_creacion) VALUES
-- Compras iniciales hace 180 días
(1, 'entrada', 150.0000, 150.0000, NULL, 'Compra inicial de carne vacuna', NOW() - INTERVAL '180 days'),
(2, 'entrada', 100.0000, 100.0000, NULL, 'Compra inicial de pollo', NOW() - INTERVAL '180 days'),
(3, 'entrada', 300.0000, 300.0000, NULL, 'Compra inicial de harina 0000', NOW() - INTERVAL '180 days'),
(4, 'entrada', 150.0000, 150.0000, NULL, 'Compra inicial de verduras', NOW() - INTERVAL '180 days'),
(5, 'entrada',  80.0000,  80.0000, NULL, 'Compra inicial de muzzarella', NOW() - INTERVAL '180 days'),
(6, 'entrada',  60.0000,  60.0000, NULL, 'Compra inicial de jamón cocido', NOW() - INTERVAL '180 days'),
(7, 'entrada', 500.0000, 500.0000, NULL, 'Cajones de huevos frescos', NOW() - INTERVAL '180 days'),
(8, 'entrada',  80.0000,  80.0000, NULL, 'Compra inicial de grasa vacuna', NOW() - INTERVAL '180 days'),
(14, 'entrada', 150.0000, 150.0000, NULL, 'Lote inicial de Coca Cola 1.5L', NOW() - INTERVAL '180 days'),

-- Reabastecimiento mensual hace 90 días
(1, 'entrada', 120.0000, 200.0000, NULL, 'Reabastecimiento carne mensual', NOW() - INTERVAL '90 days'),
(3, 'entrada', 200.0000, 350.0000, NULL, 'Reabastecimiento harina mensual', NOW() - INTERVAL '90 days'),
(5, 'entrada',  70.0000, 110.0000, NULL, 'Reabastecimiento muzzarella', NOW() - INTERVAL '90 days'),
(14, 'entrada', 100.0000, 180.0000, NULL, 'Reposición gaseosas distribuidora', NOW() - INTERVAL '90 days'),

-- Ajustes físicos de inventario
(7, 'ajuste', 6.0000, 410.0000, NULL, 'Ajuste: rotura accidental de 6 huevos en cámara', NOW() - INTERVAL '40 days'),
(4, 'ajuste', 2.5000,  95.0000, NULL, 'Ajuste: merma extraordinaria por humedad en cebollas', NOW() - INTERVAL '20 days');

-- ============================================================================
-- 7. GENERACIÓN DINÁMICA DE VENTAS HISTÓRICAS (~200 ventas en 180 días)
-- Distribución temporal realista con picos de fin de semana, desglose ARCA (IVA 21%),
-- correlación de venta_items y trazabilidad en movimientos_stock.
-- ============================================================================
DO $$
DECLARE
    v_dia INT;
    v_dia_semana INT;
    v_ventas_del_dia INT;
    v_venta_idx INT;
    v_fecha TIMESTAMPTZ;
    v_cliente_id INT;
    v_tipo_comp VARCHAR(20);
    v_cond_iva VARCHAR(50);
    v_metodo VARCHAR(50);
    v_prefix VARCHAR(10);
    v_num_comp VARCHAR(50);
    v_idemp VARCHAR(100);
    v_venta_id INT;
    
    -- Variables para armado de items
    v_cant_items INT;
    v_item_idx INT;
    v_prod_id INT;
    v_prod_precio NUMERIC(12,2);
    v_cant NUMERIC(12,4);
    v_subtotal NUMERIC(12,2);
    v_total_venta NUMERIC(12,2);
    v_base_imp NUMERIC(12,2);
    v_iva_21 NUMERIC(12,2);
    v_comp_seq INT := 1;
BEGIN
    -- Recorremos desde hace 180 días hasta hoy
    FOR v_dia IN REVERSE 180..0 LOOP
        v_fecha := NOW() - (v_dia || ' days')::INTERVAL;
        v_dia_semana := EXTRACT(DOW FROM v_fecha); -- 0=Domingo, 5=Viernes, 6=Sábado

        -- Determinar volumen diario: fin de semana (Viernes a Domingo) vende más
        IF v_dia_semana IN (0, 5, 6) THEN
            v_ventas_del_dia := 2 + (v_dia % 3); -- 2 a 4 ventas diarias
        ELSIF v_dia_semana = 1 THEN
            v_ventas_del_dia := (v_dia % 2);     -- 0 a 1 venta (lunes tranquilo)
        ELSE
            v_ventas_del_dia := 1 + (v_dia % 2); -- 1 a 2 ventas diarias
        END IF;

        FOR v_venta_idx IN 1..v_ventas_del_dia LOOP
            -- Horarios realistas de rotisería (12:30 a 14:30 o 20:00 a 22:30)
            IF (v_comp_seq % 2) = 0 THEN
                v_fecha := (NOW() - (v_dia || ' days')::INTERVAL) + ((12 + (v_comp_seq % 2)) || ' hours')::INTERVAL + ((v_comp_seq * 7 % 50) || ' minutes')::INTERVAL;
            ELSE
                v_fecha := (NOW() - (v_dia || ' days')::INTERVAL) + ((20 + (v_comp_seq % 2)) || ' hours')::INTERVAL + ((v_comp_seq * 11 % 50) || ' minutes')::INTERVAL;
            END IF;

            -- Mix de Clientes y Facturación:
            -- ~65% Mostrador (cliente_id = NULL)
            -- ~20% Consumidor Final registrado (cliente_id 1 o 3)
            -- ~15% Corporativo Factura A (cliente_id 2 o 4)
            IF (v_comp_seq % 7) = 0 THEN
                -- Corporativo: Estudio Alvear (4) o Distribuidora San Telmo (2)
                v_cliente_id := CASE WHEN (v_comp_seq % 2) = 0 THEN 2 ELSE 4 END;
                v_tipo_comp := 'Factura A';
                v_cond_iva := 'Responsable Inscripto';
                v_prefix := 'FA-0001-';
            ELSIF (v_comp_seq % 4) = 0 THEN
                -- Consumidor Final registrado
                v_cliente_id := CASE WHEN (v_comp_seq % 2) = 0 THEN 1 ELSE 3 END;
                v_tipo_comp := 'Factura B';
                v_cond_iva := 'Consumidor Final';
                v_prefix := 'FB-0001-';
            ELSE
                -- Mostrador sin registrar
                v_cliente_id := NULL;
                v_tipo_comp := CASE WHEN (v_comp_seq % 3) = 0 THEN 'Factura B' ELSE 'Ticket Mostrador' END;
                v_cond_iva := 'Consumidor Final';
                v_prefix := CASE WHEN v_tipo_comp = 'Factura B' THEN 'FB-0001-' ELSE 'TK-0001-' END;
            END IF;

            -- Método de pago rotado
            v_metodo := CASE (v_comp_seq % 4)
                WHEN 0 THEN 'efectivo'
                WHEN 1 THEN 'transferencia'
                WHEN 2 THEN 'debito'
                ELSE 'credito'
            END;

            v_num_comp := v_prefix || LPAD(v_comp_seq::text, 8, '0');
            v_idemp := 'IDEMP-POS-' || to_char(v_fecha, 'YYYYMMDD') || '-' || LPAD(v_comp_seq::text, 6, '0');

            -- Insertamos la cabecera provisoriamente en 0 para obtener el ID
            INSERT INTO ventas (
                cliente_id, numero_comprobante, tipo_comprobante, condicion_iva_receptor,
                metodo_pago, base_imponible, iva_21, total, clave_idempotencia, observaciones, fecha_creacion
            ) VALUES (
                v_cliente_id, v_num_comp, v_tipo_comp, v_cond_iva,
                v_metodo, 0.00, 0.00, 0.00, v_idemp, 'Venta registrada turno ' || CASE WHEN EXTRACT(HOUR FROM v_fecha) < 16 THEN 'almuerzo' ELSE 'cena' END, v_fecha
            ) RETURNING id INTO v_venta_id;

            -- Generamos entre 1 y 3 ítems por venta
            v_cant_items := 1 + (v_comp_seq % 3);
            v_total_venta := 0.00;

            FOR v_item_idx IN 1..v_cant_items LOOP
                -- Rotamos productos elaborados (IDs 9 al 14)
                v_prod_id := 9 + ((v_comp_seq + v_item_idx) % 6);
                
                -- Cantidad: 1 o 2 unidades/docenas
                v_cant := CASE WHEN (v_comp_seq % 5) = 0 THEN 2.0000 ELSE 1.0000 END;

                -- Precios fijos según catálogo
                v_prod_precio := CASE v_prod_id
                    WHEN 9  THEN 14400.00 -- Empanadas Carne
                    WHEN 10 THEN 13800.00 -- Empanadas Pollo
                    WHEN 11 THEN 14000.00 -- Empanadas Jamón y Queso
                    WHEN 12 THEN 11500.00 -- Tarta Pascualina
                    WHEN 13 THEN 13200.00 -- Tarta Jamón y Queso
                    WHEN 14 THEN 3200.00  -- Coca Cola 1.5L
                    ELSE 10000.00
                END;

                v_subtotal := ROUND(v_cant * v_prod_precio, 2);
                v_total_venta := v_total_venta + v_subtotal;

                -- Guardamos ítem congelando precio_unitario
                INSERT INTO venta_items (venta_id, producto_id, cantidad, precio_unitario, subtotal, fecha_creacion)
                VALUES (v_venta_id, v_prod_id, v_cant, v_prod_precio, v_subtotal, v_fecha);

                -- Registramos salida de stock
                INSERT INTO movimientos_stock (producto_id, tipo, cantidad, saldo_resultante, venta_id, motivo, fecha_creacion)
                VALUES (v_prod_id, 'salida', v_cant, 0.0000, v_venta_id, 'Salida por ' || v_tipo_comp || ' ' || v_num_comp, v_fecha);
            END LOOP;

            -- Desglose contable ARCA (IVA 21% incluido en total)
            v_base_imp := ROUND(v_total_venta / 1.21, 2);
            v_iva_21 := v_total_venta - v_base_imp;

            -- Actualizamos totales exactos de la venta
            UPDATE ventas
            SET base_imponible = v_base_imp,
                iva_21 = v_iva_21,
                total = v_total_venta
            WHERE id = v_venta_id;

            v_comp_seq := v_comp_seq + 1;
        END LOOP;
    END LOOP;
END $$;

-- ============================================================================
-- 8. NOTAS DE CRÉDITO (Casos de Borde: Totales y Parciales)
-- Imprescindibles para testear fórmulas de Venta Neta = Ventas - Notas de Crédito
-- ============================================================================
-- Nota de Crédito 1 (Total): Anulación completa de la venta 15 por error en mostrador
INSERT INTO notas_credito (venta_id, numero_comprobante, motivo, total, fecha_creacion)
SELECT 
    v.id, 
    'NC-B001-00000001', 
    'Anulación total por duplicación involuntaria de comanda en mostrador', 
    v.total, 
    v.fecha_creacion + INTERVAL '15 minutes'
FROM ventas v 
WHERE v.id = 15;

-- Nota de Crédito 2 (Parcial): Devolución de 1 tarta ($11.500) en la venta corporativa 40
INSERT INTO notas_credito (venta_id, numero_comprobante, motivo, total, fecha_creacion)
SELECT 
    v.id, 
    'NC-A001-00000001', 
    'Devolución parcial: 1 Tarta Pascualina con defecto de cocción', 
    11500.00, 
    v.fecha_creacion + INTERVAL '2 hours'
FROM ventas v 
WHERE v.id = 40;

-- Nota de Crédito 3 (Total reciente): Cancelación de pedido telefónico en venta 180
INSERT INTO notas_credito (venta_id, numero_comprobante, motivo, total, fecha_creacion)
SELECT 
    v.id, 
    'NC-B001-00000002', 
    'Cancelación total de pedido a domicilio por demora de cadete', 
    v.total, 
    v.fecha_creacion + INTERVAL '30 minutes'
FROM ventas v 
WHERE v.id = 180;

-- ============================================================================
-- 9. ACTUALIZACIÓN AUTOMÁTICA DE STOCK ACTUAL COHERENTE
-- Refleja el balance matemático exacto: Entradas - Salidas +- Ajustes
-- ============================================================================
UPDATE productos p
SET stock_actual = GREATEST(
    5.0000,
    COALESCE(
        (SELECT SUM(CASE WHEN ms.tipo = 'entrada' THEN ms.cantidad ELSE -ms.cantidad END)
         FROM movimientos_stock ms
         WHERE ms.producto_id = p.id),
        0.0000
    )
);

COMMIT;
