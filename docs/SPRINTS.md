# Planificación de Sprints - SistemaDeGestionGastronomico

Distribución temporal de Historias de Usuario organizadas en iteraciones de desarrollo.

## Sprint 1: Cimientos Core, Base de Datos y Maestras Iniciales
- **Objetivo:** Dejar operativo el esquema físico en PostgreSQL 15+, la arquitectura FastAPI en 3 capas con logging/testing/CI y los primeros CRUD maestros base.
- **Duración:** 2 semanas
- **Capacidad:** 20 SP

### Historias asignadas:
- **Esquema físico PostgreSQL 15+ y restricciones de integridad** (5 SP) - Prioridad: Alta
  *Descripción:* Como operador de confianza quiero contar con una base de datos relacional en 3FN con tipos NUMERIC, auditoría TIMESTAMPTZ y restricciones ON DELETE RESTRICT para garantizar la integridad financiera e histórica del negocio
- **Arquitectura base FastAPI en 3 capas, logging rotativo y endpoint /health** (5 SP) - Prioridad: Alta
  *Descripción:* Como operador de confianza quiero que el backend implemente la arquitectura Routers-Services-Repositories, logging estructurado rotativo y GET /health con SELECT 1 para asegurar mantenibilidad y diagnóstico rápido de fallos
- **Suite de pruebas con pytest (rollback aislado), Docker y GitHub Actions CI** (5 SP) - Prioridad: Media
  *Descripción:* Como operador de confianza quiero contar con tests de integración aislados con cobertura mínima del 70%, contenedores Docker y pipeline CI para validar automáticamente cada cambio sin romper flujos críticos
- **CRUD de proveedores con borrado lógico** (2 SP) - Prioridad: Alta
  *Descripción:* Como operador de confianza quiero crear, listar, editar y desactivar proveedores (nombre, contacto, rubro y notas) para mantener ordenado mi directorio de abastecimiento
- **CRUD flexible de categorías y productos con control de stock opcional** (3 SP) - Prioridad: Alta
  *Descripción:* Como operador de confianza quiero crear, editar y desactivar categorías y productos definiendo precio de venta, costo manual opcional y el indicador controla_stock para operar sin bloqueos de inventario cuando no lleve stock estricto

---

## Sprint 2: Insumos, Recetas Progresivas y Motor de Costeo
- **Objetivo:** Habilitar la gestión de insumos con historial por proveedor, el armado progresivo de recetas (Nivel 1 y 2), el recálculo automático de márgenes y la carga masiva vía Staging.
- **Duración:** 2 semanas
- **Capacidad:** 20 SP

### Historias asignadas:
- **Gestión de insumos, costo de reposición e historial cronológico por proveedor** (5 SP) - Prioridad: Alta
  *Descripción:* Como operador de confianza quiero registrar y actualizar insumos con su costo de reposición vigente guardando automáticamente el historial en historial_precios_insumo para comparar variaciones de precios entre proveedores
- **Actualización masiva de precios de insumos mediante Staging y UPSERT** (5 SP) - Prioridad: Media
  *Descripción:* Como operador de confianza quiero importar listas de precios de proveedores a la tabla staging_precios_proveedor, validar errores y aplicar UPSERT por external_id para actualizar múltiples costos sin duplicar registros
- **Armado progresivo de recetas gastronómicas (Nivel 1 y Nivel 2)** (5 SP) - Prioridad: Alta
  *Descripción:* Como operador de confianza quiero vincular insumos a un producto sin exigir cantidades inicialmente (Nivel 1) y poder editar luego cantidad_tanda, merma_pct y rinde_unidades (Nivel 2) para estructurar mis recetas gradualmente
- **Recálculo automático de costos unitarios y márgenes ante cambios de insumos** (5 SP) - Prioridad: Alta
  *Descripción:* Como operador de confianza quiero que al modificar el costo de reposición de un insumo se recalculen automáticamente los costos y márgenes de los productos con receta Nivel 2 para ajustar mis precios a tiempo y no perder plata

---

## Sprint 3: Cuaderno Digital de Pedidos, Ventas ACID y Clientes
- **Objetivo:** Completar el flujo transaccional de clientes, pedidos ACID con congelamiento histórico e idempotencia, seguimiento de señas/estados y anulaciones inmutables.
- **Duración:** 2 semanas
- **Capacidad:** 20 SP

### Historias asignadas:
- **Directorio básico de clientes con búsqueda rápida y borrado lógico** (2 SP) - Prioridad: Alta
  *Descripción:* Como operador de confianza quiero crear, buscar, editar y desactivar clientes frecuentes con su WhatsApp y notas para agilizar la toma de pedidos y el seguimiento de saldos
- **Registro de pedidos ACID con congelamiento histórico, TICKET_X e idempotencia** (8 SP) - Prioridad: Alta
  *Descripción:* Como operador de confianza quiero registrar pedidos de clientes frecuentes u ocasionales con clave_idempotencia única, congelando precio_unitario y costo_unitario en venta_items y emitiendo TICKET_X (iva = 0) para resguardar la rentabilidad histórica y evitar duplicados
- **Seguimiento independiente de estado de pedido, señas y medios de pago** (3 SP) - Prioridad: Alta
  *Descripción:* Como operador de confianza quiero actualizar de forma independiente el estado del pedido (Pendiente, Entregado, Cancelado) y el estado del pago (Pendiente, Seña, Pagado) junto al medio de pago para reemplazar el cuaderno manual
- **Anulaciones inmutables mediante notas de crédito y kardex de stock** (5 SP) - Prioridad: Media
  *Descripción:* Como operador de confianza quiero registrar anulaciones totales o parciales en notas_credito y movimientos de entrada/ajuste en movimientos_stock sin borrar registros históricos para mantener trazabilidad contable

---

## Sprint 4: Compras, Tablero Financiero, Marca y Base Frontend
- **Objetivo:** Cerrar los endpoints de compras, reportes de rentabilidad, identidad de marca y plantillas de WhatsApp, e inicializar la estructura web en Next.js con Diseño Suizo.
- **Duración:** 2 semanas
- **Capacidad:** 20 SP

### Historias asignadas:
- **Registro simple de compras de insumos con vínculo opcional a historial de precios** (3 SP) - Prioridad: Alta
  *Descripción:* Como operador de confianza quiero cargar compras de insumos (fecha, proveedor, descripción, monto y medio de pago) para contrastar los egresos reales del negocio contra las ventas cobradas
- **Tablero de números claros con métricas semanales, mensuales y ranking de productos** (5 SP) - Prioridad: Alta
  *Descripción:* Como operador de confianza quiero consultar por rango de fechas las ventas cobradas, saldos pendientes, costo histórico de mercadería vendida, compras, ganancia neta estimada y ranking por margen y volumen para tomar decisiones con datos reales
- **Gestión de identidad de marca y horarios de atención** (2 SP) - Prioridad: Baja
  *Descripción:* Como operador de confianza quiero configurar el nombre del negocio, logo y horarios de apertura y cierre por día en configuracion_marca para centralizar la identidad del emprendimiento
- **CRUD de plantillas de mensajes preestablecidos de WhatsApp** (3 SP) - Prioridad: Media
  *Descripción:* Como operador de confianza quiero crear, editar y utilizar plantillas de WhatsApp con variables dinámicas ({cliente}, {detalle}, {total}) para responder confirmaciones, avisos de entrega y solicitudes de seña en segundos
- **Layout base, navegación y sistema de Diseño Suizo en Dark Mode WCAG AA** (5 SP) - Prioridad: Alta
  *Descripción:* Como operador de confianza quiero una interfaz web mobile-first en Next.js y Tailwind con fondo oscuro de alto contraste, tipografía clara y un solo color de acento para operar cómodamente desde celular o escritorio

---

## Sprint 5: Interfaz Web Operativa y Entrega del MVP
- **Objetivo:** Implementar el flujo sin retroceso para alta de productos/recetas y todas las vistas operativas mobile-first conectadas al backend.
- **Duración:** 2 semanas
- **Capacidad:** 20 SP

### Historias asignadas:
- **Flujo sin retroceso para alta de productos, categorías inline y recetas progresivas** (5 SP) - Prioridad: Alta
  *Descripción:* Como operador de confianza quiero crear productos, agregar categorías inline y vincular insumos rápidos desde una misma pantalla sin volver atrás para evitar fricción y cargar el catálogo en pocos clics
- **Vistas operativas de Pedidos, Insumos, Proveedores, Compras, Clientes y Tablero** (8 SP) - Prioridad: Alta
  *Descripción:* Como operador de confianza quiero pantallas ágiles para cargar pedidos en máximo 3 pasos, actualizar precios de insumos viendo productos afectados, disparar mensajes de WhatsApp y visualizar el tablero de rentabilidad

---

