# Esquema de Base de Datos — May Delicias (PostgreSQL 15+)

> **Paradigma:** Relacional Monolítico Single-Tenant | **Normalización:** 3FN (con excepción contable controlada en `venta_items` para congelamiento histórico) | **Precisión:** `NUMERIC` estricto (sin `FLOAT`) | **Auditoría:** `TIMESTAMPTZ` | **PKs:** `INT GENERATED ALWAYS AS IDENTITY`.

---

## 1. Tablas Maestras (Ciclo de Vida: Soft Delete vía `eliminado_en`)

### 1.1 `categorias`
| Columna | Tipo de Dato | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `INT` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único |
| `nombre` | `VARCHAR(100)` | `NOT NULL`, `UNIQUE` | Nombre de la categoría |
| `creado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Fecha de creación |
| `actualizado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Última modificación |
| `eliminado_en` | `TIMESTAMPTZ` | `NULL` | Marca de borrado lógico |

### 1.2 `proveedores`
| Columna | Tipo de Dato | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `INT` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único |
| `nombre` | `VARCHAR(150)` | `NOT NULL` | Nombre o razón social |
| `contacto` | `VARCHAR(100)` | `NULL` | Teléfono, WhatsApp o email |
| `rubro` | `VARCHAR(100)` | `NULL` | Rubro principal (ej. Carnicería, Mayorista) |
| `notas` | `TEXT` | `NULL` | Observaciones comerciales |
| `creado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Fecha de creación |
| `actualizado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Última modificación |
| `eliminado_en` | `TIMESTAMPTZ` | `NULL` | Marca de borrado lógico |

### 1.3 `insumos`
| Columna | Tipo de Dato | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `INT` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único |
| `external_id` | `VARCHAR(100)` | `UNIQUE`, `NULL` | Clave externa para migraciones/UPSERT (`Staging`) |
| `nombre` | `VARCHAR(150)` | `NOT NULL` | Nombre del insumo |
| `unidad_medida` | `VARCHAR(20)` | `NOT NULL` | Unidad base (`kg`, `g`, `l`, `ml`, `unidad`) |
| `proveedor_habitual_id` | `INT` | `FK -> proveedores(id) ON DELETE RESTRICT`, `NULL` | Proveedor de referencia |
| `costo_reposicion` | `NUMERIC(12,2)` | `NOT NULL`, `CHECK (costo_reposicion >= 0)` | Costo vigente por unidad de medida |
| `creado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Fecha de creación |
| `actualizado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Última actualización de precio/datos |
| `eliminado_en` | `TIMESTAMPTZ` | `NULL` | Marca de borrado lógico |

### 1.4 `productos`
| Columna | Tipo de Dato | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `INT` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único |
| `sku` | `VARCHAR(50)` | `NOT NULL`, `UNIQUE` | Código interno del producto |
| `nombre` | `VARCHAR(150)` | `NOT NULL` | Nombre comercial |
| `categoria_id` | `INT` | `NOT NULL`, `FK -> categorias(id) ON DELETE RESTRICT` | Categoría asociada |
| `precio_venta` | `NUMERIC(12,2)` | `NOT NULL`, `CHECK (precio_venta >= 0)` | Precio de venta vigente |
| `costo_unitario_manual` | `NUMERIC(12,2)` | `NULL`, `CHECK (costo_unitario_manual >= 0)` | Costo manual opcional (cuando no hay receta con cantidades) |
| `rinde_unidades` | `NUMERIC(12,4)` | `NULL`, `CHECK (rinde_unidades > 0)` | Rendimiento por tanda (*Batch Costing*) |
| `controla_stock` | `BOOLEAN` | `NOT NULL`, `DEFAULT FALSE` | Habilita o desactiva el bloqueo/descuento estricto |
| `stock_actual` | `NUMERIC(12,4)` | `NOT NULL`, `DEFAULT 0`, `CHECK (stock_actual >= 0)` | Existencia física actual |
| `creado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Fecha de creación |
| `actualizado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Última modificación |
| `eliminado_en` | `TIMESTAMPTZ` | `NULL` | Marca de borrado lógico |

### 1.5 `receta_insumos` *(Relación N:M Progresiva)*
| Columna | Tipo de Dato | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `INT` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único |
| `producto_id` | `INT` | `NOT NULL`, `FK -> productos(id) ON DELETE RESTRICT` | Producto elaborado |
| `insumo_id` | `INT` | `NOT NULL`, `FK -> insumos(id) ON DELETE RESTRICT` | Insumo componente |
| `cantidad_tanda` | `NUMERIC(12,4)` | `NULL`, `CHECK (cantidad_tanda > 0)` | Cantidad por tanda (`NULL` en Nivel 1 de carga rápida) |
| `merma_pct` | `NUMERIC(5,2)` | `NOT NULL`, `DEFAULT 0`, `CHECK (merma_pct >= 0 AND merma_pct < 100)` | Porcentaje de merma estimada |
| `creado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Fecha de creación |
| `actualizado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Última modificación |
| **Constraint** | `UNIQUE (producto_id, insumo_id)` | — | Evita duplicar el mismo insumo en una receta |

### 1.6 `clientes`
| Columna | Tipo de Dato | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `INT` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único |
| `nombre` | `VARCHAR(150)` | `NOT NULL` | Nombre y apellido |
| `whatsapp` | `VARCHAR(30)` | `NULL` | Teléfono / WhatsApp de contacto |
| `notas` | `TEXT` | `NULL` | Dirección habitual o preferencias |
| `creado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Fecha de creación |
| `actualizado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Última modificación |
| `eliminado_en` | `TIMESTAMPTZ` | `NULL` | Marca de borrado lógico |

---

## 2. Tablas Transaccionales e Históricas (Ciclo de Vida: Append-Only / Inmutables)

### 2.1 `ventas` *(Pedidos y Ventas)*
| Columna | Tipo de Dato | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `INT` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único |
| `clave_idempotencia` | `VARCHAR(100)` | `NOT NULL`, `UNIQUE` | Prevención de duplicados (`HTTP 409`) |
| `cliente_id` | `INT` | `NULL`, `FK -> clientes(id) ON DELETE RESTRICT` | Cliente registrado (`NULL` si es ocasional) |
| `cliente_ocasional_nombre` | `VARCHAR(150)` | `NULL` | Nombre rápido cuando `cliente_id IS NULL` |
| `canal_origen` | `VARCHAR(30)` | `NOT NULL`, `DEFAULT 'WHATSAPP'` | `WHATSAPP`, `MESSENGER`, `MOSTRADOR` |
| `fecha_entrega` | `TIMESTAMPTZ` | `NULL` | Fecha y hora pactada de entrega |
| `estado_pedido` | `VARCHAR(20)` | `NOT NULL`, `DEFAULT 'PENDIENTE'`, `CHECK (estado_pedido IN ('PENDIENTE', 'ENTREGADO', 'CANCELADO'))` | Estado operativo del pedido |
| `estado_pago` | `VARCHAR(20)` | `NOT NULL`, `DEFAULT 'PENDIENTE'`, `CHECK (estado_pago IN ('PENDIENTE', 'SENA', 'PAGADO'))` | Estado financiero del cobro |
| `medio_pago` | `VARCHAR(30)` | `NULL`, `CHECK (medio_pago IN ('EFECTIVO', 'MERCADO_PAGO', 'CUENTA_DNI', 'TRANSFERENCIA'))` | Medio de pago principal |
| `monto_sena` | `NUMERIC(12,2)` | `NOT NULL`, `DEFAULT 0`, `CHECK (monto_sena >= 0)` | Monto adelantado (si aplica) |
| `tipo_comprobante` | `VARCHAR(20)` | `NOT NULL`, `DEFAULT 'TICKET_X'` | `TICKET_X` por defecto (preparado para `FACTURA_C`, `FACTURA_B`, `FACTURA_A`) |
| `base_imponible` | `NUMERIC(12,2)` | `NOT NULL`, `CHECK (base_imponible >= 0)` | Neto gravado (igual a `total` en `TICKET_X`) |
| `iva_21` | `NUMERIC(12,2)` | `NOT NULL`, `DEFAULT 0`, `CHECK (iva_21 >= 0)` | `0.00` en `TICKET_X` (preparado para ARCA) |
| `total` | `NUMERIC(12,2)` | `NOT NULL`, `CHECK (total >= 0)` | Importe total de la operación |
| `observaciones` | `TEXT` | `NULL` | Notas del pedido |
| `creado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Timestamp inmutable de creación |

### 2.2 `venta_items` *(Congelamiento Histórico de Precio y Costo)*
| Columna | Tipo de Dato | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `INT` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único |
| `venta_id` | `INT` | `NOT NULL`, `FK -> ventas(id) ON DELETE RESTRICT` | Venta padre |
| `producto_id` | `INT` | `NOT NULL`, `FK -> productos(id) ON DELETE RESTRICT` | Producto vendido |
| `cantidad` | `NUMERIC(12,4)` | `NOT NULL`, `CHECK (cantidad > 0)` | Cantidad vendida |
| `precio_unitario` | `NUMERIC(12,2)` | `NOT NULL`, `CHECK (precio_unitario >= 0)` | **Precio congelado** al momento de la venta |
| `costo_unitario` | `NUMERIC(12,2)` | `NOT NULL`, `CHECK (costo_unitario >= 0)` | **Costo congelado** (receta o manual) al momento de la venta |

### 2.3 `notas_credito` *(Anulaciones Compensatorias)*
| Columna | Tipo de Dato | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `INT` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único |
| `venta_id` | `INT` | `NOT NULL`, `FK -> ventas(id) ON DELETE RESTRICT` | Venta anulada total o parcialmente |
| `monto` | `NUMERIC(12,2)` | `NOT NULL`, `CHECK (monto > 0)` | Importe compensado |
| `motivo` | `TEXT` | `NOT NULL` | Justificación de la anulación |
| `creado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Fecha de emisión |

### 2.4 `movimientos_stock` *(Kardex Inmutable)*
| Columna | Tipo de Dato | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `INT` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único |
| `producto_id` | `INT` | `NOT NULL`, `FK -> productos(id) ON DELETE RESTRICT` | Producto afectado |
| `tipo` | `VARCHAR(20)` | `NOT NULL`, `CHECK (tipo IN ('ENTRADA', 'SALIDA', 'AJUSTE'))` | Sentido del movimiento |
| `cantidad` | `NUMERIC(12,4)` | `NOT NULL`, `CHECK (cantidad <> 0)` | Magnitud del movimiento |
| `venta_id` | `INT` | `NULL`, `FK -> ventas(id) ON DELETE RESTRICT` | Referencia si proviene de una venta |
| `observaciones` | `TEXT` | `NULL` | Detalle del ajuste o ingreso |
| `creado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Timestamp del movimiento |

### 2.5 `compras` *(Registro Simple de Egresos por Insumos)*
| Columna | Tipo de Dato | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `INT` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único |
| `fecha` | `DATE` | `NOT NULL`, `DEFAULT CURRENT_DATE` | Fecha del gasto |
| `proveedor_id` | `INT` | `NULL`, `FK -> proveedores(id) ON DELETE RESTRICT` | Proveedor asociado (opcional) |
| `descripcion` | `TEXT` | `NOT NULL` | Detalle de insumos comprados |
| `monto_total` | `NUMERIC(12,2)` | `NOT NULL`, `CHECK (monto_total > 0)` | Importe abonado |
| `medio_pago` | `VARCHAR(30)` | `NOT NULL`, `CHECK (medio_pago IN ('EFECTIVO', 'MERCADO_PAGO', 'CUENTA_DNI', 'TRANSFERENCIA'))` | Medio de pago utilizado |
| `creado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Timestamp de registro |

### 2.6 `historial_precios_insumo` *(Trazabilidad por Proveedor)*
| Columna | Tipo de Dato | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `INT` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único |
| `insumo_id` | `INT` | `NOT NULL`, `FK -> insumos(id) ON DELETE RESTRICT` | Insumo relevado |
| `proveedor_id` | `INT` | `NULL`, `FK -> proveedores(id) ON DELETE RESTRICT` | Proveedor que informó/cobró el precio |
| `compra_id` | `INT` | `NULL`, `FK -> compras(id) ON DELETE RESTRICT` | Vínculo opcional con una compra registrada |
| `precio_unitario` | `NUMERIC(12,2)` | `NOT NULL`, `CHECK (precio_unitario >= 0)` | Precio unitario registrado |
| `registrado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Fecha del registro histórico |

---

## 3. Tablas de Configuración y Soporte ETL

### 3.1 `configuracion_marca` *(Registro Único)*
| Columna | Tipo de Dato | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `INT` | `PK`, `CHECK (id = 1)` | Garantiza una única fila de configuración |
| `nombre_negocio` | `VARCHAR(150)` | `NOT NULL` | Nombre comercial |
| `logo_url` | `TEXT` | `NULL` | URL o ruta del logotipo |
| `horarios` | `JSONB` | `NOT NULL`, `DEFAULT '{}'` | Horarios de apertura y cierre por día |
| `actualizado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Última modificación |

### 3.2 `plantillas_whatsapp`
| Columna | Tipo de Dato | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `INT` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador único |
| `nombre` | `VARCHAR(100)` | `NOT NULL`, `UNIQUE` | Nombre descriptivo (ej. `Confirmación de Pedido`) |
| `evento` | `VARCHAR(50)` | `NOT NULL` | Contexto de uso (`CONFIRMACION`, `LISTO`, `SENA`, `OTRO`) |
| `contenido` | `TEXT` | `NOT NULL` | Texto con placeholders (`{cliente}`, `{detalle}`, `{total}`) |
| `creado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Fecha de creación |
| `actualizado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Última modificación |
| `eliminado_en` | `TIMESTAMPTZ` | `NULL` | Marca de borrado lógico |

### 3.3 `staging_precios_proveedor` *(Tabla Auxiliar de Migración)*
| Columna | Tipo de Dato | Restricciones | Descripción |
| :--- | :--- | :--- | :--- |
| `id` | `INT` | `PK`, `GENERATED ALWAYS AS IDENTITY` | Identificador de fila cruda |
| `external_id_raw` | `VARCHAR(100)` | `NULL` | Código del proveedor sin limpiar |
| `nombre_raw` | `VARCHAR(255)` | `NULL` | Nombre del insumo sin limpiar |
| `precio_raw` | `VARCHAR(50)` | `NULL` | Precio en texto plano para validación previa |
| `proveedor_raw` | `VARCHAR(150)` | `NULL` | Nombre del proveedor en el archivo |
| `cargado_en` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT NOW()` | Fecha de ingesta del lote |

---

## 4. Índices y Relaciones Clave

```sql
-- Índices parciales para consultas rápidas de registros activos (Soft Delete)
CREATE INDEX idx_productos_activos ON productos (categoria_id) WHERE eliminado_en IS NULL;
CREATE INDEX idx_insumos_activos ON insumos (proveedor_habitual_id) WHERE eliminado_en IS NULL;
CREATE INDEX idx_clientes_activos ON clientes (nombre) WHERE eliminado_en IS NULL;
CREATE INDEX idx_proveedores_activos ON proveedores (nombre) WHERE eliminado_en IS NULL;

-- Índices para Tablero de Control, Pedidos y Reportes Históricos
CREATE INDEX idx_ventas_fecha_estados ON ventas (creado_en DESC, estado_pedido, estado_pago);
CREATE INDEX idx_ventas_cliente ON ventas (cliente_id);
CREATE INDEX idx_venta_items_venta ON venta_items (venta_id);
CREATE INDEX idx_venta_items_producto ON venta_items (producto_id);
CREATE INDEX idx_compras_fecha_proveedor ON compras (fecha DESC, proveedor_id);
CREATE INDEX idx_historial_precios_insumo_fecha ON historial_precios_insumo (insumo_id, registrado_en DESC);
CREATE INDEX idx_movimientos_stock_producto_fecha ON movimientos_stock (producto_id, creado_en DESC);
```

### Mapa de Relaciones Principales
* `categorias (1) ──< (N) productos`
* `proveedores (1) ──< (N) insumos`
* `proveedores (1) ──< (N) compras`
* `insumos (1) ──< (N) historial_precios_insumo >── (1) proveedores`
* `productos (1) ──< (N) receta_insumos >── (1) insumos`
* `clientes (1) ──< (N) ventas` *(opcional para cliente ocasional)*
* `ventas (1) ──< (N) venta_items >── (1) productos`
* `ventas (1) ──< (N) notas_credito`
* `productos (1) ──< (N) movimientos_stock >── (0..1) ventas`