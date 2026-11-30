-- ============================================================================
-- MAY DELICIAS - GESTIÓN GASTRONÓMICA
-- Archivo: db/03_queries_cuadratura.sql
-- Motor: PostgreSQL 15+
-- Propósito: Consultas analíticas de auditoría, cuadratura y control de gestión
-- Cumplimiento: ESTANDARES_Y_REGLAS_PROYECTO.md
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. REPORTE DE VENTAS NETAS
-- Objetivo: Obtener el resumen por venta (una única fila por comprobante)
--           mostrando cliente ('MOSTRADOR' si cliente_id es NULL), total bruto,
--           total acreditado/anulado en notas de crédito y la venta neta real.
-- Regla: Excluye nc.total del GROUP BY para evitar duplicaciones por comprobante.
-- ----------------------------------------------------------------------------
SELECT 
    v.id AS venta_id,
    v.numero_comprobante,
    COALESCE(c.nombre, 'MOSTRADOR') AS nombre_cliente,
    v.total AS total_bruto,
    COALESCE(SUM(nc.total), 0.00) AS total_nota_credito,
    v.total - COALESCE(SUM(nc.total), 0.00) AS venta_neta
FROM ventas AS v
LEFT JOIN clientes AS c ON v.cliente_id = c.id
LEFT JOIN notas_credito AS nc ON nc.venta_id = v.id
GROUP BY
    v.id,
    v.numero_comprobante,
    c.nombre,
    v.total
ORDER BY 
    v.id ASC;


-- ----------------------------------------------------------------------------
-- 2. CUADRATURA CABECERA VS. DETALLE
-- Objetivo: Verificar la integridad matemática entre la cabecera (ventas.total)
--           y la sumatoria de sus líneas (SUM(venta_items.subtotal)).
-- Regla: Utiliza HAVING para filtrar y devolver ÚNICAMENTE las ventas que 
--        presenten descuadre o discrepancia. En un sistema sano, debe arrojar 0 filas.
-- ----------------------------------------------------------------------------
SELECT 
    v.id AS venta_id,
    v.numero_comprobante,
    v.fecha_creacion,
    v.total AS total_cabecera,
    COALESCE(SUM(vi.subtotal), 0.00) AS total_detalle,
    v.total - COALESCE(SUM(vi.subtotal), 0.00) AS diferencia
FROM ventas AS v
LEFT JOIN venta_items AS vi ON v.id = vi.venta_id
GROUP BY 
    v.id,
    v.numero_comprobante,
    v.fecha_creacion,
    v.total
HAVING 
    v.total <> COALESCE(SUM(vi.subtotal), 0.00)
ORDER BY 
    v.id ASC;


-- ----------------------------------------------------------------------------
-- 3. AUDITORÍA DE HUÉRFANOS (ELABORADOS SIN RECETA)
-- Objetivo: Identificar productos activos (eliminado_en IS NULL) de tipo 'elaborado'
--           que no poseen ninguna ficha técnica cargada en receta_insumos.
-- Importancia: Si un producto elaborado no tiene receta, el sistema no puede
--              costearlo automáticamente ni descontar materias primas del stock.
-- ----------------------------------------------------------------------------
SELECT 
    p.id AS producto_id,
    p.sku,
    p.nombre AS producto_elaborado,
    p.precio_venta,
    p.costo_unitario,
    p.stock_actual,
    p.unidad_medida,
    cat.nombre AS categoria
FROM productos AS p
INNER JOIN categorias AS cat ON p.categoria_id = cat.id
LEFT JOIN receta_insumos AS ri ON p.id = ri.producto_id
WHERE 
    p.tipo = 'elaborado'
    AND p.eliminado_en IS NULL
    AND ri.id IS NULL
ORDER BY 
    p.nombre ASC;


-- ----------------------------------------------------------------------------
-- 4. COSTO TEÓRICO REAL POR PRODUCTO ELABORADO (CON MERMA TÉCNICA)
-- Objetivo: Calcular el costo de reposición teórico de cada producto elaborado
--           a partir de sus insumos componentes, aplicando la fórmula de merma:
--           cantidad_requerida / (1 - merma_pct / 100.0) * costo_unitario.
-- Reglas:
--   - Alerta mediante CASE WHEN si algún insumo tiene costo_unitario IS NULL.
--   - Compara contra el costo_unitario actualmente cargado en el producto.
--   - Calcula el margen bruto proyectado sobre el precio_venta actual.
-- ----------------------------------------------------------------------------
SELECT 
    p.id AS producto_id,
    p.sku,
    p.nombre AS producto_elaborado,
    p.precio_venta,
    p.costo_unitario AS costo_registrado,
    ROUND(
        SUM(
            (ri.cantidad_requerida / (1.0 - (ri.merma_pct / 100.0))) * COALESCE(ins.costo_unitario, 0.00)
        ), 
        2
    ) AS costo_teorico_calculado,
    ROUND(
        p.precio_venta - SUM(
            (ri.cantidad_requerida / (1.0 - (ri.merma_pct / 100.0))) * COALESCE(ins.costo_unitario, 0.00)
        ),
        2
    ) AS margen_bruto_unitario,
    CASE 
        WHEN COUNT(CASE WHEN ins.costo_unitario IS NULL THEN 1 END) > 0 
            THEN 'ALERTA: Hay insumos sin costo_unitario'
        ELSE 'OK'
    END AS estado_costeo
FROM productos AS p
INNER JOIN receta_insumos AS ri ON p.id = ri.producto_id
INNER JOIN productos AS ins ON ri.insumo_id = ins.id
WHERE 
    p.tipo = 'elaborado'
    AND p.eliminado_en IS NULL
GROUP BY 
    p.id, 
    p.sku, 
    p.nombre, 
    p.precio_venta, 
    p.costo_unitario
ORDER BY 
    p.nombre ASC;
