# 11. Historial Cronológico de Precios por Insumo y Proveedor (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (10 registros sembrados en `historial_precios_insumo` en los últimos 30 días).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Consultar el historial cronológico del insumo 1 (`Carne Picada Especial`):
   `curl.exe -i http://127.0.0.1:8000/insumos/1/historial-precios`
2. Consultar el historial cronológico del proveedor 2 (`Distribuidora Pringles Mayorista`):
   `curl.exe -i http://127.0.0.1:8000/proveedores/2/historial-precios`
3. Consultar IDs inexistentes y un proveedor desactivado (`id=4`):
   `curl.exe -i http://127.0.0.1:8000/insumos/999999/historial-precios`
   `curl.exe -i http://127.0.0.1:8000/proveedores/4/historial-precios`
4. Ejecutar los tests de integración:
   `pytest tests/test_insumos.py -v`

## Resultado esperado
- Mensaje visible:
  - `GET /insumos/1/historial-precios` devuelve 3 registros ordenados por `registrado_en DESC` (`9500.00`, `9100.00`, `8600.00`) con `proveedor_nombre`, `compra_fecha` y `compra_descripcion`.
  - `GET /proveedores/2/historial-precios` devuelve únicamente registros con `proveedor_id: 2` ordenados de más reciente a más antiguo.
  - IDs inexistentes o desactivados responden HTTP `404` con `codigo: "MD-CORE-004"` (`"El registro solicitado no existe o fue desactivado."`).
- Dónde verificar: Respuestas HTTP de `/insumos/{id}/historial-precios` y `/proveedores/{id}/historial-precios`, Swagger (`/docs`) y salida de `pytest tests/test_insumos.py -v`.
- Código HTTP esperado: 200 (activos) / 404 (MD-CORE-004)
