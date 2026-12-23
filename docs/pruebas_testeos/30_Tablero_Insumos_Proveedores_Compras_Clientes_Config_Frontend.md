# 30. Tablero Principal, Insumos + Impacto/Staging, Proveedores, Compras, Clientes y Configuración (Frontend)

## Prerequisitos
- Backend FastAPI corriendo en `http://localhost:8000` (`.venv` activado: `uvicorn app.main:app --reload`) y base de datos PostgreSQL sembrada con `db/02_seed.sql` (cubre las 15 tablas completas con datos realistas para validar KPIs, ranking, historial de precios, staging, compras, clientes, marca y plantillas WhatsApp).
- Archivo `frontend/.env.local` configurado con `NEXT_PUBLIC_API_URL=http://localhost:8000`.
- Frontend activo (`cd frontend` y `npm run dev`) en `http://localhost:3000`.

## Pasos
1. **Tablero Principal (`/`) — Semanal vs. Mensual:**
   - Abrir `http://localhost:3000` en viewport móvil (`375px`) y escritorio (`1280px`).
   - Verificar que se muestran los accesos rápidos **Nuevo Pedido** (`/pedidos/nuevo`) y **Actualizar Precio** (`/insumos`).
   - Alternar entre **Semanal (7d)** y **Mensual (30d)** y comprobar que se actualizan los 6 KPIs financieros (`GET /reportes/resumen`) y la tabla de **Ranking de Productos** (`GET /reportes/ranking`), alternando además entre **Por margen** y **Por volumen**.
2. **Insumos (`/insumos`) — Edición rápida con previsualización de impacto:**
   - Ir a `http://localhost:3000/insumos` y pulsar **Editar precio** sobre un insumo vinculado a recetas Nivel 2 (ej. `Carne Picada Especial` o `Harina 0000`).
   - Ingresar un nuevo costo (ej. `10500.00`) y pulsar **Ver impacto** (`GET /insumos/{id}/productos-afectados?nuevo_costo=10500.00`).
   - Verificar la lista de productos afectados con **Costo actual → proyectado** y **Margen actual → proyectado** antes de pulsar **Confirmar nuevo precio** (`PATCH /insumos/{id}`).
3. **Importador Staging (`/insumos/importar`):**
   - Pulsar **Importar Staging** desde `/insumos`.
   - Usar **Cargar ejemplo** (o pegar una fila con precio inválido para probar `MD-INSU-004`), ejecutar **Cargar a Staging**, **Validar lote** y **Procesar UPSERT**, confirmando el resumen de actualizados/creados e historial registrado.
4. **Proveedores e historial cronológico (`/proveedores`):**
   - Ir a `http://localhost:3000/proveedores`, crear un proveedor nuevo y pulsar **Historial precios** sobre un proveedor sembrado para verificar el listado cronológico (`GET /proveedores/{id}/historial-precios`).
5. **Compras (`/compras`) y Clientes (`/clientes`):**
   - En `http://localhost:3000/compras`, filtrar por proveedor y registrar una nueva compra (`POST /compras`) vinculando opcionalmente la actualización de precio de un insumo.
   - En `http://localhost:3000/clientes`, buscar por nombre o WhatsApp (`GET /clientes?q=`), crear/editar un cliente y probar el borrado lógico con confirmación inline.
6. **Configuración completa (`/configuracion`):**
   - Verificar **Estado del Sistema** (`GET /health` -> `Conectado`).
   - Editar nombre/horarios en **Identidad de Marca y Horarios** (`PATCH /configuracion/marca`); probar un horario inválido (`apertura >= cierre`) para verificar el banner `MD-CONF-002`.
   - Crear/editar/desactivar una plantilla en **Plantillas de WhatsApp** (`/plantillas-whatsapp`), comprobando ausencia total de scroll horizontal en `375px` y `1280px`.

## Resultado esperado
- Mensaje visible: KPIs y ranking actualizados en `/`; previsualización de impacto en `/insumos`; `UPSERT completado` en `/insumos/importar`; `Identidad y horarios actualizados.` y `Conectado` en `/configuracion`.
- Dónde verificar: `/`, `/insumos`, `/insumos/importar`, `/proveedores`, `/compras`, `/clientes` y `/configuracion` en `375px` y `1280px`.
- Código HTTP esperado: `200 OK` en lecturas/actualizaciones, `201 Created` en altas (`POST /insumos`, `POST /proveedores`, `POST /compras`, `POST /clientes`, `POST /plantillas-whatsapp`), `400`/`422` (`MD-INSU-004`, `MD-CONF-002`) ante datos inválidos.
