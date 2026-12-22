# 15. Motor Determinista de Batch Costing en CosteoService (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (Producto 1 con 4 insumos en `receta_insumos`, rinde 4 docenas, 15% merma en carne y 10% en cebolla; Producto 4 en Nivel 1 con `costo_unitario_manual=5200.00`).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Consultar el producto 1 (`Docena Empanadas de Carne`) para verificar el cálculo exacto en `Decimal` con `ROUND_HALF_UP`:
   `curl.exe -i http://127.0.0.1:8000/productos/1`
2. Consultar el producto 4 (`Tarta Jamón y Queso Entera`, Nivel 1 sin cantidades) y el producto 5 (`Coca-Cola 1.5L`, sin receta) para verificar el fallback a `costo_unitario_manual`:
   `curl.exe -i http://127.0.0.1:8000/productos/4`
   `curl.exe -i http://127.0.0.1:8000/productos/5`
3. Consultar el listado completo `GET /productos` y verificar que todos los productos exponen `costo_vigente` y `margen_pct`:
   `curl.exe -i http://127.0.0.1:8000/productos`
4. Ejecutar la suite automatizada de productos y costeo:
   `pytest tests/test_productos.py -v`

## Resultado esperado
- Mensaje visible:
  - `GET /productos/1` devuelve `costo_vigente: "7681.99"` y `margen_pct: "47.02"`.
  - `GET /productos/4` devuelve `costo_vigente: "5200.00"` y `margen_pct: "52.73"` (fallback a `costo_unitario_manual` sin error por falta de cantidades/rinde).
  - `GET /productos/5` devuelve `costo_vigente: "2100.00"` y `margen_pct: "40.00"`.
- Dónde verificar: Respuestas HTTP de `GET /productos` y `GET /productos/{id}`, Swagger (`/docs`) y salida de `pytest tests/test_productos.py -v`.
- Código HTTP esperado: 200
