# REQUISITOS_SISTEMADEGESTIONGASTRONOMICO.md

## 1. Requisitos Funcionales

### Roles de Usuario (Alcance MVP)
* **Operador Único de Confianza (Administrador / Mamá):** Acceso directo a todos los módulos operativos sin restricciones complejas de permisos. La segregación formal de roles (`dueno` / `empleado`) queda diferida a una fase posterior.

### Módulo 1: Catálogo de Productos, Insumos y Recetas Progresivas
* **RF-01 — Gestión Flexible de Productos y Categorías:** Permitir crear, listar, editar y desactivar mediante borrado lógico (`eliminado_en`) categorías y productos. El alta de un producto debe permitir carga rápida (nombre, categoría, precio de venta y costo unitario manual opcional) en un solo flujo continuo, sin exigir la definición inmediata de una receta.
* **RF-02 — Gestión de Insumos y Costo de Reposición:** Permitir registrar y actualizar insumos (nombre, unidad de medida, proveedor habitual y costo de reposición vigente). Soportar actualización rápida de precios (individual o mediante carga estructurada con tabla `Staging` e identificador externo `external_id`) para reflejar variaciones de proveedores.
* **RF-03 — Armado Progresivo de Recetas Gastronómicas (Batch Costing):** Permitir asociar a cualquier producto una receta de forma incremental:
  * **Nivel 1 (Carga inicial rápida):** Vincular únicamente la lista de insumos que componen el producto sin exigir cantidades, para comenzar a registrar de inmediato.
  * **Nivel 2 (Refinamiento posterior):** Editar la receta en cualquier momento para incorporar cantidades exactas por tanda, porcentaje de merma (`merma_pct`) y rendimiento total (`rinde_unidades`), habilitando el cálculo automático del costo unitario real.
* **RF-04 — Recálculo Automático de Costos y Márgenes:** Al actualizar el precio de un insumo, recalcular automáticamente el costo unitario vigente de todos los productos cuya receta tenga cantidades cargadas e incluya ese insumo, exponiendo el margen de ganancia actualizado y el impacto sobre el precio de venta.
* **RF-05 — Control de Stock Opcional (No Bloqueante):** Incluir un indicador configurable por producto (`controla_stock`) que permita operar sin control estricto de inventario en el día a día (evitando bloqueos de venta por falta de carga de insumos), conservando la capacidad de registrar movimientos de entrada, salida y ajuste cuando se decida activar el control.

### Módulo 2: Gestión de Pedidos, Ventas y Cobros (Cuaderno Digital)
* **RF-06 — Registro Rápido de Pedidos:** Permitir cargar pedidos recibidos por WhatsApp o Facebook Messenger seleccionando cliente (registrado u ocasional), productos, cantidades, fecha/hora de entrega y observaciones en la menor cantidad de pasos posible.
* **RF-07 — Seguimiento de Estado de Pedido y Pago:** Gestionar de forma independiente el estado operativo del pedido (`Pendiente`, `Entregado`, `Cancelado`) y el estado del pago (`Seña / Adelanto`, `Pagado`, `Pendiente de cobro`), registrando el medio de pago utilizado (`Efectivo`, `Mercado Pago`, `Cuenta DNI` u otra transferencia).
* **RF-08 — Congelamiento Histórico de Precio y Costo Unitario:** Al confirmar una venta, persistir de forma inmutable en cada ítem del detalle (`venta_items`) tanto el `precio_unitario` cobrado como el `costo_unitario` vigente en ese momento. Cualquier actualización posterior de precios de insumos o productos no debe modificar los montos ni la rentabilidad histórica de ventas anteriores.
* **RF-09 — Comprobante Interno por Defecto y Preparación Fiscal:** Registrar todas las ventas del MVP como comprobante interno no fiscal (`TICKET_X`, con `iva = 0`), manteniendo la estructura de datos preparada (`base_imponible`, `iva_21`, tipo de comprobante) para una futura integración fiscal con ARCA (WSAA/WSFEv1).
* **RF-10 — Inmutabilidad de Ventas y Anulaciones:** Impedir el borrado físico de ventas registradas (modelo *Append-Only*). Toda anulación o devolución total o parcial debe registrarse como un movimiento compensatorio trazable (`notas_credito` / registro de anulación).
* **RF-11 — Idempotencia en Registro de Ventas:** Validar cada operación de creación de venta con una `clave_idempotencia` única para impedir duplicaciones ante reintentos de red o envíos repetidos.

### Módulo 3: Clientes, Proveedores, Compras y Tablero de Control
* **RF-12 — Directorio Básico de Clientes:** Permitir crear, buscar, editar y desactivar (borrado lógico) clientes frecuentes con sus datos de contacto básicos para agilizar la toma de pedidos y el seguimiento de señas o saldos pendientes.
* **RF-13 — Gestión de Proveedores e Historial de Precios:** Permitir crear, editar y desactivar (borrado lógico) proveedores (nombre, contacto, rubro y notas), manteniendo un historial cronológico de los precios cobrados por cada insumo y proveedor para comparar variaciones y facilitar decisiones de compra.
* **RF-14 — Registro Simple de Compras de Insumos:** Permitir cargar gastos de compra de insumos (fecha, proveedor, detalle/insumos, monto y medio de pago) vinculándolos opcionalmente al historial de precios del proveedor, para contrastar egresos del negocio frente a ventas cobradas sin imponer arqueos estrictos de caja diaria.
* **RF-15 — Tablero de Números Claros (Reportes):** Presentar métricas consolidadas por rango de fechas (semanal y mensual): total de ventas cobradas, saldo pendiente de cobro, costo estimado de mercadería vendida (calculado sobre el `costo_unitario` congelado histórico), total de compras de insumos, ganancia neta estimada y ranking de productos por margen y volumen.

### Módulo 4: Configuración de Marca y Mensajería
* **RF-16 — Configuración de Identidad de Marca:** Permitir administrar los datos del negocio desde un panel dedicado: nombre comercial, logo, y horarios de apertura y cierre por día.
* **RF-17 — Plantillas de Mensajes Preestablecidos para WhatsApp:** Permitir crear, editar y copiar/disparar mensajes predefinidos para la gestión de pedidos por WhatsApp (ej. confirmación de pedido, pedido listo para retirar/enviar, solicitud de seña o datos de transferencia), con variables dinámicas básicas (nombre del cliente, detalle, total).

---

## 2. Requisitos No Funcionales

### Rendimiento y Disponibilidad
* **RNF-01 — Latencia de API:** Los endpoints REST de lectura y escritura en FastAPI + Uvicorn deben responder en menos de 300 ms en el percentil 95 bajo carga operativa normal en PostgreSQL 15+.
* **RNF-02 — Verificación de Salud:** El backend debe exponer un endpoint `GET /health` que verifique activamente la conectividad con PostgreSQL mediante `SELECT 1`.

### Integridad de Datos y Precisión Financiera
* **RNF-03 — Exactitud Numérica:** Todos los valores monetarios, cantidades de recetas y porcentajes de merma deben representarse con `Decimal` en Python (Pydantic v2) y `NUMERIC(12,2)` / `NUMERIC(12,4)` en PostgreSQL. Queda prohibido el uso de tipos de punto flotante (`float`).
* **RNF-04 — Transaccionalidad ACID e Idempotencia:** Las operaciones compuestas (creación de venta, ítems y movimientos de stock cuando aplique) deben ejecutarse dentro de una única transacción ACID con rollback automático ante fallos. La duplicación de `clave_idempotencia` debe responder con HTTP `409 Conflict`.
* **RNF-05 — Integridad Referencial y Auditoría Temporal:** Base de datos normalizada en 3FN (con excepción contable controlada para el congelamiento de precio y costo en `venta_items`), restricciones `ON DELETE RESTRICT` sobre históricos y campos de auditoría temporal en formato `TIMESTAMPTZ` (`creado_en`, `actualizado_en`, `eliminado_en`).

### Arquitectura, Calidad de Código y Testing
* **RNF-06 — Separación de Capas:** El backend debe respetar estrictamente la Arquitectura en 3 Capas (`Routers` → `Services` → `Repositories`) utilizando SQLAlchemy 2.0, DTOs diferenciados en Pydantic v2 (`Create`, `Update`, `Response`) y *Type Hints* obligatorios.
* **RNF-07 — Testing Automatizado:** Suite de pruebas de integración con `pytest` y `httpx` ejecutada con aislamiento transaccional (savepoint + rollback por prueba), garantizando una cobertura mínima del 70% global y del 100% en flujos de cálculo de costos, congelamiento histórico, ventas ACID e idempotencia.
* **RNF-08 — Infraestructura y Despliegue:** Frontend en Next.js + TypeScript + Tailwind CSS desplegable en Vercel. Backend preparado para contenedorización con `Docker` / `docker-compose` y validación automática de `pytest` mediante GitHub Actions CI.

### Seguridad
* **RNF-09 — Protección OWASP Base:** Consultas 100% parametrizadas a través de SQLAlchemy 2.0 (prevención de SQL Injection), manejo exclusivo de secretos mediante variables de entorno (`.env` + `pydantic-settings`, excluido del repositorio), configuración explícita de CORS y sanitización de errores HTTP sin exponer trazas internas (*stack traces*).
* **RNF-10 — Extensibilidad de Autenticación:** Arquitectura preparada para incorporar autenticación basada en JWT con hashing seguro (`argon2`/`bcrypt`) y control de acceso por roles (`dueno`/`empleado`) en fase posterior.

### Trazabilidad y Observabilidad
* **RNF-11 — Logs Estructurados:** Uso de la librería estándar `logging` de Python con niveles (`INFO`, `WARNING`, `ERROR`), etiquetas por módulo y rotación de archivos de log, prohibiendo el uso de `print()` en código productivo.

### Usabilidad, Diseño y Accesibilidad
* **RNF-12 — Sistema de Diseño Suizo:** Interfaz minimalista basada en jerarquía tipográfica clara, grilla estricta, abundante espacio en blanco y ausencia de elementos decorativos innecesarios.
* **RNF-13 — Legibilidad y Contraste (Dark Mode):** Paleta de fondo oscuro/gris profundo con texto claro que cumpla un ratio de contraste mínimo WCAG AA (4.5:1) y un único color de acento reservado para acciones principales y estados críticos.
* **RNF-14 — Fricción Mínima y Flujos sin Retroceso:** Diseño *mobile-first* completamente operable desde celular y escritorio, priorizando la menor cantidad de clics posibles y la divulgación progresiva. En especial durante la **creación de productos**, el usuario debe poder completar el alta (e incluso crear una categoría o vincular insumos rápidos) desde el mismo flujo sin verse obligado a navegar hacia atrás ni perder el contexto de lo que está cargando.

---