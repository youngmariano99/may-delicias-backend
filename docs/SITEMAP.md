## 3. Sitemap / Arquitectura de Información

```text
/ (Raíz — Panel Principal / Tablero de Números)
├── Resumen Semanal / Mensual (Ventas cobradas, Pendientes, Costo estimado, Ganancia)
├── Ranking de Productos por Margen y Volumen
└── Accesos Rápidos ("Nuevo Pedido", "Actualizar Precio de Insumo")

/pedidos (Cuaderno Digital de Pedidos y Ventas)
├── Listado Activo (Filtros por Estado de Pedido y Estado de Pago + Acción rápida WhatsApp)
├── /pedidos/nuevo (Carga rápida: Cliente, Ítems, Seña/Pago, Medio de Pago, Entrega)
└── /pedidos/[id] (Detalle con precio/costo congelado, cambio de estado, cobro o anulación)

/productos (Catálogo y Recetas Progresivas)
├── Listado de Productos (Precio actual, Costo vigente, Margen %, Estado activo)
├── /productos/nuevo (Alta en 1 pantalla: datos base, categoría inline, receta opcional y flag controla_stock)
└── /productos/[id]
    ├── Datos Generales y Precio de Venta
    └── Constructor de Receta Progresivo (Solo insumos inicialmente → Cantidades, Merma % y Rinde cuando se desee)

/insumos (Materias Primas y Precios de Reposición)
├── Listado de Insumos (Unidad, Proveedor habitual, Costo actual, Última actualización)
├── Edición Rápida de Precio (Con previsualización de productos afectados)
└── /insumos/importar (Actualización masiva controlada vía Staging)

/proveedores (Directorio e Historial de Precios)
├── Listado de Proveedores (Nombre, Contacto, Rubro)
├── /proveedores/nuevo (Alta rápida)
└── /proveedores/[id] (Datos de contacto + Historial cronológico de precios por insumo y compras)

/compras (Registro Simple de Compras de Insumos)
├── Listado de Compras por Fecha y Proveedor
└── /compras/nueva (Fecha, Proveedor, Detalle/Insumos, Monto, Medio de Pago)

/clientes (Directorio de Clientes)
├── Listado y Buscador Rápido (Con indicador de saldo pendiente si aplica)
└── Alta / Edición de Cliente (Nombre, WhatsApp, Notas)

/configuracion (Marca, Mensajería y Sistema)
├── Identidad de Marca (Nombre del negocio, Logo, Horarios de apertura y cierre)
├── Mensajes Preestablecidos de WhatsApp (Plantillas editables para pedidos)
├── Gestión de Categorías de Productos
└── Estado del Sistema (Verificación de conexión /health y parámetros base)