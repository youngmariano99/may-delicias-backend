# ERRORS.md — Diccionario Estandarizado de Excepciones (May Delicias)

> **Convención de Nomenclatura:** `MD-[MÓDULO]-[CORRELATIVO]` (ej. `MD-VENT-001`).  
> **Política OWASP:** Ninguna respuesta HTTP debe exponer *stack traces*, consultas SQL ni nombres internos de columnas. El detalle técnico se registra únicamente en `logs/app.log` asociado al `request_id`.  
> **Tono UX (Diseño Suizo):** Mensajes breves, directos, sin jerga técnica y orientados a la acción inmediata.

---

## 1. Módulo Core, Validación e Infraestructura (`CORE`)

| Código de Error | Mensaje para el Usuario | Capa / Estado HTTP | Acción Sugerida para Resolución |
| :--- | :--- | :--- | :--- |
| `MD-CORE-001` | Algunos datos ingresados no son válidos. Revisá los campos marcados. | Router (Pydantic v2) / `422 Unprocessable Entity` | Corregir el formato, tipo de dato (ej. `Decimal` en importes) o completar los campos obligatorios. |
| `MD-CORE-002` | El servicio no puede conectarse con la base de datos en este momento. | Core / `503 Service Unavailable` | Verificar estado de PostgreSQL mediante `GET /health` y revisar conexión en `.env`. |
| `MD-CORE-003` | Ocurrió un error inesperado al procesar la operación. Intentá nuevamente. | Global Handler / `500 Internal Server Error` | Consultar `logs/app.log` filtrando por `request_id` para diagnosticar la excepción no controlada. |
| `MD-CORE-004` | El registro solicitado no existe o fue desactivado. | Service / `404 Not Found` | Verificar que el `id` exista y que `eliminado_en IS NULL`. |

---

## 2. Módulo Productos, Categorías y Recetas Progresivas (`PROD`)

| Código de Error | Mensaje para el Usuario | Capa / Estado HTTP | Acción Sugerida para Resolución |
| :--- | :--- | :--- | :--- |
| `MD-PROD-001` | Ya existe un producto registrado con ese código SKU. | Service / `409 Conflict` | Ingresar un `sku` diferente o editar el producto existente. |
| `MD-PROD-002` | La categoría seleccionada no existe o fue desactivada. | Service / `404 Not Found` | Seleccionar una categoría activa o crear una nueva inline desde el alta de producto. |
| `MD-PROD-003` | Ya existe una categoría con ese nombre. | Service / `409 Conflict` | Utilizar la categoría existente o elegir un nombre distinto. |
| `MD-PROD-004` | No se puede desactivar la categoría porque tiene productos activos asociados. | Repository / `409 Conflict` | Reasignar o desactivar los productos de la categoría antes de darla de baja (`ON DELETE RESTRICT`). |
| `MD-PROD-005` | El insumo ya forma parte de la receta de este producto. | Service / `409 Conflict` | Editar la cantidad o merma del insumo ya vinculado en lugar de agregarlo nuevamente. |
| `MD-PROD-006` | La merma debe ser un porcentaje entre 0% y menor a 100%. | Router / Service / `422 Unprocessable Entity` | Corregir `merma_pct` para que cumpla `0 <= merma_pct < 100`. |
| `MD-PROD-007` | Para calcular el costo por receta, cargá las cantidades y el rendimiento de la tanda. | Service / `400 Bad Request` | Completar `cantidad_tanda` en los insumos y `rinde_unidades > 0` en el producto, o usar `costo_unitario_manual`. |

---

## 3. Módulo Insumos, Proveedores y Staging ETL (`INSU`)

| Código de Error | Mensaje para el Usuario | Capa / Estado HTTP | Acción Sugerida para Resolución |
| :--- | :--- | :--- | :--- |
| `MD-INSU-001` | Ya existe un insumo registrado con ese identificador externo. | Service / `409 Conflict` | Usar el flujo de actualización (`UPSERT`) o verificar el `external_id`. |
| `MD-INSU-002` | El proveedor seleccionado no existe o está inactivo. | Service / `404 Not Found` | Seleccionar un proveedor activo o dejar el campo vacío. |
| `MD-INSU-003` | El costo de reposición no puede ser negativo. | Router / `422 Unprocessable Entity` | Ingresar un importe mayor o igual a `0.00`. |
| `MD-INSU-004` | Se detectaron filas con precios inválidos en el archivo importado. | Service (Staging) / `400 Bad Request` | Revisar las filas observadas en `staging_precios_proveedor` (ej. `precio_raw` no numérico) antes de ejecutar el `UPSERT`. |
| `MD-INSU-005` | No se puede desactivar el insumo porque está vinculado a recetas activas. | Repository / `409 Conflict` | Quitar el insumo de las recetas activas antes de aplicar *Soft Delete*. |

---

## 4. Módulo Pedidos, Ventas y Notas de Crédito (`VENT`)

| Código de Error | Mensaje para el Usuario | Capa / Estado HTTP | Acción Sugerida para Resolución |
| :--- | :--- | :--- | :--- |
| `MD-VENT-001` | Este pedido ya fue registrado anteriormente. | Service / `409 Conflict` | Evitar el reenvío; la `clave_idempotencia` ya existe en `ventas`. Consultar el pedido creado. |
| `MD-VENT-002` | El pedido debe incluir al menos un producto con cantidad mayor a cero. | Router / Service / `400 Bad Request` | Agregar al menos un ítem válido en `venta_items`. |
| `MD-VENT-003` | No hay stock suficiente para completar la venta del producto seleccionado. | Repository / Service / `400 Bad Request` | El rollback ACID revirtió la operación. Ajustar la cantidad, cargar entrada de stock o desactivar `controla_stock`. |
| `MD-VENT-004` | El monto de la seña no puede superar el total del pedido. | Service / `400 Bad Request` | Verificar `monto_sena <= total` o marcar el estado de pago como `PAGADO`. |
| `MD-VENT-005` | Las ventas registradas no se pueden eliminar ni modificar en sus importes. | Service / `405 Method Not Allowed` | Respetar inmutabilidad (*Append-Only*). Emitir una nota de crédito para anular total o parcialmente. |
| `MD-VENT-006` | El monto de la nota de crédito supera el saldo disponible de la venta. | Service / `400 Bad Request` | Verificar que la suma de `notas_credito` previas más la nueva no exceda `ventas.total`. |
| `MD-VENT-007` | Transición de estado de pedido no permitida. | Service / `400 Bad Request` | Un pedido `CANCELADO` no puede pasar a `ENTREGADO`. Crear un nuevo pedido si corresponde. |

---

## 5. Módulo Stock y Kardex (`STCK`)

| Código de Error | Mensaje para el Usuario | Capa / Estado HTTP | Acción Sugerida para Resolución |
| :--- | :--- | :--- | :--- |
| `MD-STCK-001` | La cantidad del movimiento de stock no puede ser cero. | Router / `422 Unprocessable Entity` | Ingresar una cantidad positiva para `ENTRADA` o distinta de cero para `AJUSTE`. |
| `MD-STCK-002` | El ajuste solicitado dejaría el stock del producto en valor negativo. | Service / `400 Bad Request` | Verificar el `stock_actual` antes de aplicar un ajuste negativo (`CHECK (stock_actual >= 0)`). |
| `MD-STCK-003` | El historial de movimientos de stock es inmutable y no puede borrarse. | Service / `405 Method Not Allowed` | Registrar un nuevo movimiento de tipo `AJUSTE` compensatorio. |

---

## 6. Módulo Clientes y Compras (`CLIC`)

| Código de Error | Mensaje para el Usuario | Capa / Estado HTTP | Acción Sugerida para Resolución |
| :--- | :--- | :--- | :--- |
| `MD-CLIC-001` | El cliente seleccionado no existe o fue desactivado. | Service / `404 Not Found` | Seleccionar un cliente activo o registrar el pedido con `cliente_ocasional_nombre`. |
| `MD-CLIC-002` | El monto de la compra debe ser mayor a cero. | Router / `422 Unprocessable Entity` | Ingresar un `monto_total > 0` válido. |
| `MD-CLIC-003` | Medio de pago no reconocido por el sistema. | Router / `422 Unprocessable Entity` | Usar un valor permitido: `EFECTIVO`, `MERCADO_PAGO`, `CUENTA_DNI` o `TRANSFERENCIA`. |

---

## 7. Módulo Configuración de Marca y WhatsApp (`CONF`)

| Código de Error | Mensaje para el Usuario | Capa / Estado HTTP | Acción Sugerida para Resolución |
| :--- | :--- | :--- | :--- |
| `MD-CONF-001` | Ya existe una plantilla de WhatsApp con ese nombre. | Service / `409 Conflict` | Elegir un nombre único o editar la plantilla existente. |
| `MD-CONF-002` | El formato de horarios de apertura y cierre no es válido. | Router / `422 Unprocessable Entity` | Validar la estructura `JSONB` de horarios (hora de apertura anterior a la de cierre). |

---

## 8. Módulo Autenticación y Autorización (`AUTH` — Preparación Fase 2)

| Código de Error | Mensaje para el Usuario | Capa / Estado HTTP | Acción Sugerida para Resolución |
| :--- | :--- | :--- | :--- |
| `MD-AUTH-001` | Credenciales incorrectas. Verificá tu usuario y contraseña. | Auth Service / `401 Unauthorized` | Reintentar con credenciales válidas (sin revelar si falló el usuario o la contraseña). |
| `MD-AUTH-002` | Tu sesión expiró. Volvé a iniciar sesión para continuar. | Auth Middleware / `401 Unauthorized` | Renovar el token JWT iniciando sesión nuevamente. |
| `MD-AUTH-003` | No tenés permisos suficientes para realizar esta acción. | RBAC Dependency / `403 Forbidden` | Operación restringida al rol `dueno` (ej. costos, notas de crédito, reportes financieros). |