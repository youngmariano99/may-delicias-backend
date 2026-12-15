# SEED.md — Estrategia y Script de Datos Semilla (May Delicias)

> **Motor:** PostgreSQL 15+ | **Ejecución:** Idempotente mediante `TRUNCATE ... RESTART IDENTITY CASCADE` dentro de una transacción `BEGIN ... COMMIT` | **Fechas:** Relativas a `NOW()` y `CURRENT_DATE` para mantener reportes siempre vigentes.

---

## 1. Estrategia del Lote de Datos de Prueba

El lote semilla está diseñado para validar todos los flujos operativos, financieros y de borde del sistema sin depender de datos estáticos obsoletos:

* **Reset limpio e idempotente:** Limpia todas las tablas y reinicia las secuencias `IDENTITY` desde `1` para garantizar claves foráneas deterministas en entornos locales y de testing.
* **Cobertura de casos de borde de negocio:**
  * **Recetas progresivas:** Productos con receta completa de Nivel 2 (`cantidad_tanda`, `merma_pct`, `rinde_unidades`), productos con receta rápida de Nivel 1 (`cantidad_tanda IS NULL`) y productos con costo manual sin receta.
  * **Control de stock híbrido:** Productos con `controla_stock = FALSE` (operación diaria flexible) y productos con `controla_stock = TRUE` (para probar descuentos atómicos y kardex).
  * **Soft Delete:** Al menos un registro desactivado (`eliminado_en IS NOT NULL`) en maestras para validar el filtrado estricto de registros activos.
  * **Congelamiento histórico:** Ventas pasadas con `precio_unitario` y `costo_unitario` inferiores a los vigentes, asegurando que los reportes históricos no se alteren al subir los precios actuales.
  * **Estados combinados:** Pedidos con cliente registrado y cliente ocasional, estados `PENDIENTE` / `ENTREGADO` / `CANCELADO`, pagos `PENDIENTE` / `SENA` / `PAGADO`, comprobante `TICKET_X` (`iva_21 = 0`) y anulaciones parciales/totales en `notas_credito`.
  * **Staging sucio:** Filas crudas en `staging_precios_proveedor` con espacios extra y precios actualizados para probar el flujo ETL con `external_id` y `UPSERT`.

---

## 2. Volumen por Entidad

| Tabla | Volumen Semilla | Propósito de Prueba |
| :--- | :---: | :--- |
| `configuracion_marca` | 1 | Registro único (`id = 1`) con horarios en `JSONB`. |
| `plantillas_whatsapp` | 4 | Eventos `CONFIRMACION`, `LISTO`, `SENA` y 1 desactivada. |
| `categorias` | 4 | 3 activas (Empanadas, Tartas, Bebidas) + 1 desactivada (*Soft Delete*). |
| `proveedores` | 4 | 3 activos (Carnicería, Mayorista, Verdulería) + 1 desactivado. |
| `insumos` | 8 | Con `external_id` único y costos de reposición vigentes. |
| `productos` | 8 | Mezcla de recetas Nivel 2, Nivel 1, costo manual, `controla_stock` y 1 inactivo. |
| `receta_insumos` | 9 | Relaciones N:M con y sin `cantidad_tanda` y distintos `merma_pct`. |
| `clientes` | 10 | 9 activos + 1 desactivado para probar búsqueda y paginación. |
| `compras` | 8 | Egresos distribuidos en los últimos 30 días por distintos medios de pago. |
| `historial_precios_insumo` | 10 | Evolución cronológica de precios de insumos por proveedor. |
| `ventas` | 30 | Generadas dinámicamente en los últimos 45 días (todos los estados y canales). |
| `venta_items` | ~55 | Detalles con `precio_unitario` y `costo_unitario` congelados. |
| `notas_credito` | 2 | 1 anulación total y 1 devolución parcial sobre ventas existentes. |
| `movimientos_stock` | 10 | Entradas iniciales, ajustes y salidas vinculadas a ventas. |
| `staging_precios_proveedor` | 4 | Lote crudo con espacios y códigos existentes/nuevos para probar ETL. |

---

## 3. Script de Siembra (`db/02_seed.sql`)

```sql
BEGIN;

-- ============================================================================
-- 0. RESET LIMPIO DE TABLAS Y SECUENCIAS
-- ============================================================================
TRUNCATE TABLE
    staging_precios_proveedor,
    plantillas_whatsapp,
    configuracion_marca,
    historial_precios_insumo,
    compras,
    movimientos_stock,
    notas_credito,
    venta_items,
    ventas,
    receta_insumos,
    productos,
    insumos,
    clientes,
    proveedores,
    categorias
RESTART IDENTITY CASCADE;

-- ============================================================================
-- 1. CONFIGURACIÓN DE MARCA Y PLANTILLAS WHATSAPP
-- ============================================================================
INSERT INTO configuracion_marca (id, nombre_negocio, logo_url, horarios)
VALUES (
    1,
    'May Delicias',
    '/assets/logo-may-delicias.png',
    '{
        "lunes": {"abierto": false},
        "martes": {"abierto": true, "apertura": "10:00", "cierre": "14:00"},
        "miercoles": {"abierto": true, "apertura": "10:00", "cierre": "21:30"},
        "jueves": {"abierto": true, "apertura": "10:00", "cierre": "21:30"},
        "viernes": {"abierto": true, "apertura": "10:00", "cierre": "22:30"},
        "sabado": {"abierto": true, "apertura": "10:00", "cierre": "22:30"},
        "domingo": {"abierto": true, "apertura": "10:00", "cierre": "15:00"}
    }'::jsonb
);

INSERT INTO plantillas_whatsapp (nombre, evento, contenido, eliminado_en) VALUES
('Confirmación de Pedido', 'CONFIRMACION', 'Hola {cliente}! Recibimos tu pedido en May Delicias: {detalle}. Total: ${total}. ¡Gracias!', NULL),
('Pedido Listo', 'LISTO', 'Hola {cliente}! Tu pedido ({detalle}) ya está listo para retirar o enviar.', NULL),
('Solicitud de Seña', 'SENA', 'Hola {cliente}! Para confirmar tu pedido ({detalle}) por ${total}, podés transferir la seña al alias may.delicias.mp.', NULL),
('Plantilla Vieja Navidad', 'OTRO', 'Mensaje promocional discontinuado.', NOW() - INTERVAL '10 days');

-- ============================================================================
-- 2. TABLAS MAESTRAS (CATEGORÍAS, PROVEEDORES, INSUMOS, PRODUCTOS, CLIENTES)
-- ============================================================================
INSERT INTO categorias (nombre, eliminado_en) VALUES
('Empanadas', NULL),
('Tartas', NULL),
('Bebidas', NULL),
('Rotisería Discontinuada', NOW() - INTERVAL '30 days');

INSERT INTO proveedores (nombre, contacto, rubro, notas, eliminado_en) VALUES
('Carnicería El Gaucho', '+54 9 2923 401122', 'Carnicería', 'Entrega martes y viernes por la mañana', NULL),
('Distribuidora Pringles Mayorista', '+54 9 2923 403344', 'Mayorista / Secos', 'Tapas, harina, aceite y descartables', NULL),
('Verdulería La Quinta', '+54 9 2923 405566', 'Verdulería', 'Cebolla y morrón por bolsa', NULL),
('Proveedor Inactivo SRL', '+54 9 2923 409999', 'Varios', 'No trabaja más en la zona', NOW() - INTERVAL '20 days');

INSERT INTO insumos (external_id, nombre, unidad_medida, proveedor_habitual_id, costo_reposicion, eliminado_en) VALUES
('PROV-CAR-01', 'Carne Picada Especial', 'kg', 1, 9500.00, NULL),
('PROV-CAR-02', 'Suprema de Pollo', 'kg', 1, 7200.00, NULL),
('PROV-MAY-01', 'Tapas de Empanada (x12)', 'unidad', 2, 1450.00, NULL),
('PROV-MAY-02', 'Queso Muzzarella', 'kg', 2, 10200.00, NULL),
('PROV-MAY-03', 'Jamón Cocido Natural', 'kg', 2, 11500.00, NULL),
('PROV-MAY-04', 'Aceite Girasol', 'l', 2, 2300.00, NULL),
('PROV-VER-01', 'Cebolla Común', 'kg', 3, 1200.00, NULL),
('PROV-VER-02', 'Huevo Maple x30', 'unidad', 3, 4800.00, NULL);

INSERT INTO productos (
    sku, nombre, categoria_id, precio_venta, costo_unitario_manual,
    rinde_unidades, controla_stock, stock_actual, eliminado_en
) VALUES
-- Nivel 2: Receta completa con cantidades, merma y rinde (por docena)
('EMP-CAR-12', 'Docena Empanadas de Carne', 1, 14500.00, NULL, 4.0000, FALSE, 0.0000, NULL),
('EMP-JYQ-12', 'Docena Empanadas Jamón y Queso', 1, 14000.00, NULL, 3.0000, FALSE, 0.0000, NULL),
('EMP-POL-12', 'Docena Empanadas de Pollo', 1, 14000.00, NULL, 4.0000, FALSE, 0.0000, NULL),
-- Nivel 1: Receta rápida (solo insumos vinculados, sin cantidades aún) + costo manual
('TAR-JYQ-01', 'Tarta Jamón y Queso Entera', 2, 11000.00, 5200.00, NULL, FALSE, 0.0000, NULL),
-- Sin receta (reventa con control de stock activo)
('BEB-COC-15', 'Coca-Cola 1.5L', 3, 3500.00, 2100.00, NULL, TRUE, 24.0000, NULL),
('BEB-AGU-15', 'Agua Mineral 1.5L', 3, 2000.00, 950.00, NULL, TRUE, 18.0000, NULL),
-- Producto con costo manual rápido sin stock estricto
('EMP-MED-06', 'Media Docena Surtida', 1, 7800.00, 3800.00, NULL, FALSE, 0.0000, NULL),
-- Producto desactivado (Soft Delete)
('EMP-HUM-12', 'Docena Empanadas de Humita (Estacional)', 1, 13500.00, 5500.00, NULL, FALSE, 0.0000, NOW() - INTERVAL '15 days');

-- Recetas Progresivas
INSERT INTO receta_insumos (producto_id, insumo_id, cantidad_tanda, merma_pct) VALUES
-- Docena Empanadas de Carne (rinde 4 docenas por tanda)
(1, 1, 2.0000, 15.00), -- 2 kg carne picada (15% merma cocción)
(1, 7, 1.5000, 10.00), -- 1.5 kg cebolla (10% merma pelado)
(1, 3, 4.0000, 0.00),  -- 4 paquetes de tapas
(1, 6, 0.2500, 0.00),  -- 0.25 l aceite
-- Docena Empanadas Jamón y Queso (rinde 3 docenas por tanda)
(2, 4, 1.0000, 2.00),  -- 1 kg muzzarella
(2, 5, 0.8000, 2.00),  -- 0.8 kg jamón
(2, 3, 3.0000, 0.00),  -- 3 paquetes de tapas
-- Tarta Jamón y Queso (Nivel 1: sin cantidades todavía)
(4, 4, NULL, 0.00),
(4, 5, NULL, 0.00);

INSERT INTO clientes (nombre, whatsapp, notas, eliminado_en) VALUES
('Lucía Fernández', '+54 9 2923 501001', 'Pide casi todos los viernes, paga por MP', NULL),
('Martín Gómez', '+54 9 2923 501002', 'Mitre 450 - Tocar timbre de arriba', NULL),
('Carolina Pereyra', '+54 9 2923 501003', 'Sin cebolla en las tartas', NULL),
('Federico Rossi', '+54 9 2923 501004', 'Paga siempre en efectivo al retirar', NULL),
('Valeria Sosa', '+54 9 2923 501005', 'Suele señar por Cuenta DNI', NULL),
('Juan Pablo Díaz', '+54 9 2923 501006', 'Entrega en comercio céntrico', NULL),
('Sofía Álvarez', '+54 9 2923 501007', 'Prefiere empanadas al horno', NULL),
('Diego Morales', '+54 9 2923 501008', 'Retira los domingos al mediodía', NULL),
('Agustina Castro', '+54 9 2923 501009', 'Cliente frecuente por Messenger', NULL),
('Cliente Duplicado Viejo', NULL, 'Dado de baja por duplicado', NOW() - INTERVAL '40 days');

-- ============================================================================
-- 3. COMPRAS E HISTORIAL DE PRECIOS DE INSUMOS
-- ============================================================================
INSERT INTO compras (fecha, proveedor_id, descripcion, monto_total, medio_pago, creado_en) VALUES
(CURRENT_DATE - 28, 1, 'Compra semanal carne picada y pollo', 48000.00, 'EFECTIVO', NOW() - INTERVAL '28 days'),
(CURRENT_DATE - 25, 2, 'Tapas, muzzarella, jamón y aceite', 62500.00, 'MERCADO_PAGO', NOW() - INTERVAL '25 days'),
(CURRENT_DATE - 20, 3, 'Bolsa de cebolla y 2 maples de huevo', 18400.00, 'EFECTIVO', NOW() - INTERVAL '20 days'),
(CURRENT_DATE - 14, 1, 'Reposición carne picada especial', 38000.00, 'CUENTA_DNI', NOW() - INTERVAL '14 days'),
(CURRENT_DATE - 12, 2, 'Bebidas para reventa y tapas de empanada', 54000.00, 'TRANSFERENCIA', NOW() - INTERVAL '12 days'),
(CURRENT_DATE - 7,  1, 'Carne picada y suprema fin de semana', 52000.00, 'MERCADO_PAGO', NOW() - INTERVAL '7 days'),
(CURRENT_DATE - 4,  2, 'Queso muzzarella y jamón cocido', 44200.00, 'CUENTA_DNI', NOW() - INTERVAL '4 days'),
(CURRENT_DATE - 2,  3, 'Cebolla y huevos frescos', 14200.00, 'EFECTIVO', NOW() - INTERVAL '2 days');

INSERT INTO historial_precios_insumo (insumo_id, proveedor_id, compra_id, precio_unitario, registrado_en) VALUES
(1, 1, 1, 8600.00, NOW() - INTERVAL '28 days'),
(1, 1, 4, 9100.00, NOW() - INTERVAL '14 days'),
(1, 1, 6, 9500.00, NOW() - INTERVAL '7 days'),
(3, 2, 2, 1300.00, NOW() - INTERVAL '25 days'),
(3, 2, 5, 1450.00, NOW() - INTERVAL '12 days'),
(4, 2, 2, 9500.00, NOW() - INTERVAL '25 days'),
(4, 2, 7, 10200.00, NOW() - INTERVAL '4 days'),
(5, 2, 7, 11500.00, NOW() - INTERVAL '4 days'),
(7, 3, 3, 1050.00, NOW() - INTERVAL '20 days'),
(7, 3, 8, 1200.00, NOW() - INTERVAL '2 days');

-- ============================================================================
-- 4. VENTAS (30 PEDIDOS EN LOS ÚLTIMOS 45 DÍAS) CON PRECIO/COSTO CONGELADO
-- ============================================================================
DO $$ DECLARE i INT; v_venta_id INT; v_fecha TIMESTAMPTZ; v_cliente_id INT; v_ocasional VARCHAR(150); v_canal VARCHAR(30); v_estado_pedido VARCHAR(20); v_estado_pago VARCHAR(20); v_medio_pago VARCHAR(30); v_sena NUMERIC(12,2); v_factor_hist NUMERIC(6,4); v_precio_p1 NUMERIC(12,2); v_costo_p1 NUMERIC(12,2); v_precio_p5 NUMERIC(12,2); v_costo_p5 NUMERIC(12,2); v_total NUMERIC(12,2); BEGIN FOR i IN 1..30 LOOP v_fecha := NOW() - ((31 - i) \vert{}\vert{} ' days')::INTERVAL; -- Simula precios históricos 10\% más bajos en las primeras 15 ventas v_factor_hist := CASE WHEN i <= 15 THEN 0.90 ELSE 1.00 END;          IF i \% 5 = 0 THEN v_cliente_id := NULL; v_ocasional := 'Cliente Ocasional #' \vert{}\vert{} i; ELSE v_cliente_id := ((i - 1) \% 9) + 1; v_ocasional := NULL; END IF;          v_canal := CASE WHEN i \% 4 = 0 THEN 'MESSENGER' ELSE 'WHATSAPP' END;          IF i <= 24 THEN v_estado_pedido := 'ENTREGADO'; v_estado_pago := 'PAGADO'; v_sena := 0.00; ELSIF i <= 27 THEN v_estado_pedido := 'PENDIENTE'; v_estado_pago := 'SENA'; v_sena := 5000.00; ELSIF i <= 29 THEN v_estado_pedido := 'PENDIENTE'; v_estado_pago := 'PENDIENTE'; v_sena := 0.00; ELSE v_estado_pedido := 'CANCELADO'; v_estado_pago := 'PENDIENTE'; v_sena := 0.00; END IF;          v_medio_pago := CASE WHEN v_estado_pago = 'PENDIENTE' THEN NULL WHEN i \% 3 = 0 THEN 'MERCADO_PAGO' WHEN i \% 3 = 1 THEN 'EFECTIVO' ELSE 'CUENTA_DNI' END;          v_precio_p1 := ROUND(14500.00 * v_factor_hist, 2); v_costo_p1  := ROUND(7100.00 * v_factor_hist, 2); v_precio_p5 := ROUND(3500.00 * v_factor_hist, 2); v_costo_p5  := ROUND(2100.00 * v_factor_hist, 2);          v_total := v_precio_p1 + CASE WHEN i \% 2 = 0 THEN v_precio_p5 ELSE 0.00 END;          INSERT INTO ventas ( clave_idempotencia, cliente_id, cliente_ocasional_nombre, canal_origen, fecha_entrega, estado_pedido, estado_pago, medio_pago, monto_sena, tipo_comprobante, base_imponible, iva_21, total, observaciones, creado_en ) VALUES ( 'seed-venta-' \vert{}\vert{} LPAD(i::TEXT, 4, '0'), v_cliente_id, v_ocasional, v_canal, v_fecha + INTERVAL '3 hours', v_estado_pedido, v_estado_pago, v_medio_pago, v_sena, 'TICKET_X', v_total, 0.00, v_total, CASE WHEN i \% 3 = 0 THEN 'Bien doradas por favor' ELSE NULL END, v_fecha ) RETURNING id INTO v_venta_id;          -- Ítem principal (Empanadas de Carne con precio y costo congelados) INSERT INTO venta_items (venta_id, producto_id, cantidad, precio_unitario, costo_unitario) VALUES (v_venta_id, 1, 1.0000, v_precio_p1, v_costo_p1);          -- Ítem secundario en ventas pares (Coca-Cola 1.5L) IF i \% 2 = 0 THEN INSERT INTO venta_items (venta_id, producto_id, cantidad, precio_unitario, costo_unitario) VALUES (v_venta_id, 5, 1.0000, v_precio_p5, v_costo_p5); END IF; END LOOP; END $$;

-- ============================================================================
-- 5. NOTAS DE CRÉDITO Y MOVIMIENTOS DE STOCK
-- ============================================================================
INSERT INTO notas_credito (venta_id, monto, motivo, creado_en) VALUES
(10, 3500.00, 'Devolución parcial: faltó entregar la bebida', NOW() - INTERVAL '19 days'),
(30, 18000.00, 'Anulación total: cliente canceló pedido antes de cocción', NOW() - INTERVAL '1 day');

INSERT INTO movimientos_stock (producto_id, tipo, cantidad, venta_id, observaciones, creado_en) VALUES
(5, 'ENTRADA', 30.0000, NULL, 'Carga inicial de stock Coca-Cola 1.5L', NOW() - INTERVAL '30 days'),
(6, 'ENTRADA', 20.0000, NULL, 'Carga inicial de stock Agua Mineral 1.5L', NOW() - INTERVAL '30 days'),
(5, 'SALIDA', -1.0000, 2, 'Venta automática #2', NOW() - INTERVAL '29 days'),
(5, 'SALIDA', -1.0000, 4, 'Venta automática #4', NOW() - INTERVAL '27 days'),
(5, 'SALIDA', -1.0000, 6, 'Venta automática #6', NOW() - INTERVAL '25 days'),
(5, 'SALIDA', -1.0000, 8, 'Venta automática #8', NOW() - INTERVAL '23 days'),
(5, 'SALIDA', -1.0000, 12, 'Venta automática #12', NOW() - INTERVAL '19 days'),
(5, 'SALIDA', -1.0000, 14, 'Venta automática #14', NOW() - INTERVAL '17 days'),
(6, 'AJUSTE', -2.0000, NULL, 'Consumo interno cocina', NOW() - INTERVAL '10 days'),
(5, 'AJUSTE', 0.0000 + 0.0001, NULL, 'Verificación de auditoría de inventario', NOW() - INTERVAL '5 days');

-- ============================================================================
-- 6. STAGING DE PRECIOS DE PROVEEDOR (DATOS CRUDOS PARA PRUEBAS ETL)
-- ============================================================================
INSERT INTO staging_precios_proveedor (external_id_raw, nombre_raw, precio_raw, proveedor_raw) VALUES
('  PROV-CAR-01 ', 'Carne Picada Especial', '10200.00', 'Carnicería El Gaucho'),
('PROV-MAY-01', '  Tapas de Empanada (x12)  ', '1600.50', 'Distribuidora Pringles Mayorista'),
('PROV-MAY-99', 'Queso Cremoso Nuevo', '8900.00', 'Distribuidora Pringles Mayorista'),
('PROV-VER-01', 'Cebolla Común', 'PRECIO_INVALIDO', 'Verdulería La Quinta');

COMMIT;
```