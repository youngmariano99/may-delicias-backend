# 23. Módulo Compras Append-Only con Vínculo Opcional a Precios de Insumos (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (8 registros semilla en `compras` distribuidos en los últimos 30 días).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Listar compras sembradas ordenadas por `fecha DESC` y filtrar por proveedor (`proveedor_id=1`):
   `curl.exe -i http://127.0.0.1:8000/compras`
   `curl.exe -i "http://127.0.0.1:8000/compras?proveedor_id=1"`
2. Registrar un egreso simple sin actualización de precios:
   `curl.exe -i -X POST http://127.0.0.1:8000/compras -H "Content-Type: application/json" -d "{\"descripcion\":\"Bolsas y bandejas\",\"monto_total\":\"25400.50\",\"medio_pago\":\"MERCADO_PAGO\"}"`
3. Registrar una compra vinculada actualizando el precio de `Carne Picada Especial` (`insumo_id=1`):
   `curl.exe -i -X POST http://127.0.0.1:8000/compras -H "Content-Type: application/json" -d "{\"proveedor_id\":1,\"descripcion\":\"Reposición carne\",\"monto_total\":\"58000.00\",\"medio_pago\":\"TRANSFERENCIA\",\"actualizaciones_precios\":[{\"insumo_id\":1,\"precio_unitario\":\"10800.00\"}]}"`
4. Verificar que `GET /insumos/1` refleja `10800.00` y que `GET /insumos/1/historial-precios` incluye el nuevo registro con `compra_id`.
5. Probar validaciones (`monto_total <= 0` -> `422 MD-CLIC-002`, medio inválido -> `422 MD-CLIC-003`, `DELETE /compras/1` -> `405`) y ejecutar:
   `pytest tests/test_compras.py -v`

## Resultado esperado
- Mensaje visible:
  - `POST /compras` responde HTTP `201`, actualiza `insumos.costo_reposicion` e inserta en `historial_precios_insumo` con `compra_id` dentro de una sola transacción ACID.
  - `GET /compras` ordena por `fecha DESC` con filtros combinables de fechas y proveedor.
  - `monto_total <= 0` responde `422 MD-CLIC-002`; medio inválido responde `422 MD-CLIC-003`; `DELETE /compras/1` responde `405`.
- Dónde verificar: Respuestas HTTP de `/compras`, `/insumos/1`, `/insumos/1/historial-precios`, Swagger (`/docs`) y salida de `pytest tests/test_compras.py -v`.
- Código HTTP esperado: 201 / 200 / 404 / 405 (Append-Only) / 422 (MD-CLIC-002, MD-CLIC-003)
