# 28. Alta de Productos sin Retroceso, Categoría Inline y Receta Progresiva (Frontend)

## Prerequisitos
- Backend FastAPI activo en `http://localhost:8000` (con `.venv` activado: `uvicorn app.main:app --reload`) y base de datos PostgreSQL sembrada con `db/02_seed.sql` (para contar con categorías e insumos disponibles).
- Archivo `frontend/.env.local` configurado con `NEXT_PUBLIC_API_URL=http://localhost:8000`.
- Servidor frontend activo (`cd frontend` y `npm run dev`) accesible en `http://localhost:3000`.

## Datos de prueba (3 productos solicitados)
1. **Producto 1 — Alta rápida sin receta (solo costo manual, `controla_stock = false`):**
   - SKU: `BEB-LIMONADA-1L` | Nombre: `Limonada Casera 1L` | Categoría existente: `Bebidas` | Precio de venta: `4500.00` | Costo manual: `1200.00` | Receta: `Sin receta`.
2. **Producto 2 — Alta con categoría nueva inline (sin perder datos cargados):**
   - SKU: `POST-FLAN-CASERO` | Nombre: `Flan Casero con Dulce de Leche` | Categoría inline nueva: `Postres Caseros` | Precio de venta: `6800.00` | Costo manual: `2400.00` | Receta: `Sin receta`.
3. **Producto 3 — Alta con receta progresiva (Nivel 1 -> Nivel 2 Batch Costing):**
   - SKU: `EMP-QUESO-12` | Nombre: `Docena Empanadas de Queso y Cebolla` | Categoría: `Empanadas` | Precio de venta: `19500.00` | Receta:
     - Primero seleccionar `Nivel 1 · Insumos` y agregar 2 insumos activos (ej. `Tapas de Empanada` y `Queso Cremoso`), comprobando que se pueden agregar sin exigir cantidades.
     - Luego alternar a `Nivel 2 · Costeo` (conservando los 2 insumos), cargar `Rinde por tanda`: `1`, `Cantidad tanda` (`12` y `0.6`) y `Merma %` (`0` y `5`), verificando la previsualización en vivo de costo unitario y margen estimado antes de guardar.

## Pasos
1. Abrir `http://localhost:3000/productos` en móvil (`375px` en DevTools) y pulsar **Nuevo Producto** (`/productos/nuevo`).
2. Verificar que el switch **Control estricto de stock** inicia **Desactivado** (`false`) por defecto.
3. **Caso 1 (Alta rápida en <= 3 interacciones principales):** Completar SKU, Nombre, Precio y Costo manual del Producto 1, seleccionar la categoría existente y pulsar **Guardar producto**. Confirmar redirección automática a `/productos?creado=BEB-LIMONADA-1L` y presencia del producto en la lista con su margen calculado.
4. **Caso 2 (Categoría inline sin retroceso):** Entrar nuevamente a `/productos/nuevo`, completar SKU, Nombre y Precio del Producto 2; luego pulsar **+ Nueva categoría**, escribir `Postres Caseros` y pulsar **Crear**. Verificar que el selector elige automáticamente `Postres Caseros` sin borrar SKU/Nombre/Precio ya cargados y guardar el producto.
5. **Caso 3 (Receta Progresiva Nivel 1 y Nivel 2):** Entrar a `/productos/nuevo`, completar datos del Producto 3, probar el agregado de insumos en **Nivel 1 · Insumos**, cambiar a **Nivel 2 · Costeo**, completar `rinde_unidades`, `cantidad_tanda` y `merma_pct`, verificar el costo y margen estimado en pantalla y pulsar **Guardar producto**.
6. **Validación de errores `MD-XXXX-NNN`:** Intentar crear nuevamente un producto con SKU duplicado (`BEB-LIMONADA-1L`) o categoría duplicada (`Postres Caseros`) y confirmar que aparece el banner inline con código `MD-PROD-001` o `MD-PROD-003` (sin `alert()` nativo).

## Resultado esperado
- Mensaje visible: `Producto <SKU> creado correctamente y disponible en el catálogo.` al volver a `/productos`, y `Categoría "Postres Caseros" creada y seleccionada.` tras el alta inline.
- Dónde verificar: `http://localhost:3000/productos/nuevo` y `http://localhost:3000/productos` (tanto en `375px` sin scroll horizontal como en `1280px`).
- Código HTTP esperado: `201 Created` en `POST /categorias`, `POST /productos` y `POST /productos/{id}/receta`; `200 OK` en `GET /productos`; `409 Conflict` (`MD-PROD-001` / `MD-PROD-003`) ante duplicados.
