# 9. Módulo Productos Actualizado con Costo Manual, Rinde y Control de Stock Opcional (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (8 productos: 7 activos con mezcla de `controla_stock=FALSE/TRUE` y costo manual + 1 desactivado `EMP-HUM-12`).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Listar productos activos y filtrar por categoría (`Bebidas`, `id=3`):
   `curl.exe -i http://127.0.0.1:8000/productos`
   `curl.exe -i "http://127.0.0.1:8000/productos?categoria_id=3"`
2. Realizar un alta rápida sin receta ni `rinde_unidades`:
   `curl.exe -i -X POST http://127.0.0.1:8000/productos -H "Content-Type: application/json" -d "{\"sku\":\"TEST-RAPIDO-01\",\"nombre\":\"Docena Empanadas Verdura\",\"categoria_id\":1,\"precio_venta\":\"14200.00\",\"costo_unitario_manual\":\"5800.00\"}"`
3. Repetir el mismo `sku` en `POST /productos` para validar conflicto `MD-PROD-001`.
4. Enviar `categoria_id: 4` (categoría desactivada del seed) en `POST /productos` para validar `MD-PROD-002`.
5. Editar `controla_stock` y `precio_venta` vía `PATCH /productos/{id}` y aplicar baja lógica vía `DELETE /productos/{id}`.
6. Ejecutar los tests de integración:
   `pytest tests/test_productos.py -v`

## Resultado esperado
- Mensaje visible:
  - Alta rápida responde `201` con `controla_stock: false`, `rinde_unidades: null` y montos en formato decimal exacto.
  - SKU duplicado responde `409` con `codigo: "MD-PROD-001"` (`"Ya existe un producto registrado con ese código SKU."`).
  - Categoría inactiva/inexistente responde `404` con `codigo: "MD-PROD-002"` (`"La categoría seleccionada no existe o fue desactivada."`).
  - `DELETE /productos/{id}` responde `204` marcando `eliminado_en` y el `GET` posterior devuelve `404` (`MD-CORE-004`).
- Dónde verificar: Respuestas HTTP de `/productos`, Swagger (`/docs`), tabla `productos` en PostgreSQL y salida de `pytest tests/test_productos.py -v`.
- Código HTTP esperado: 200 (GET/PATCH) / 201 (POST) / 204 (DELETE) / 409 (MD-PROD-001) / 404 (MD-PROD-002 y MD-CORE-004)
