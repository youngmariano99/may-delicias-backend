# 22. Kardex de Stock (movimientos_stock) para Entradas y Ajustes (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (10 registros semilla en `movimientos_stock` sobre productos con `controla_stock=TRUE`: ids 5 y 6).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Consultar el kardex inmutable del producto 5 (`Coca-Cola 1.5L`) ordenado por `creado_en DESC`:
   `curl.exe -i http://127.0.0.1:8000/productos/5/stock-movimientos`
2. Registrar una `ENTRADA` de `+10` unidades y un `AJUSTE` negativo de `-2` unidades en `POST /stock/movimientos`:
   `curl.exe -i -X POST http://127.0.0.1:8000/stock/movimientos -H "Content-Type: application/json" -d "{\"producto_id\":5,\"tipo\":\"ENTRADA\",\"cantidad\":\"10.0000\",\"observaciones\":\"Reposición\"}"`
   `curl.exe -i -X POST http://127.0.0.1:8000/stock/movimientos -H "Content-Type: application/json" -d "{\"producto_id\":5,\"tipo\":\"AJUSTE\",\"cantidad\":\"-2.0000\",\"observaciones\":\"Rotura\"}"`
3. Probar validaciones de negocio:
   - Cantidad igual a `0` (`422 MD-STCK-001`):
     `curl.exe -i -X POST http://127.0.0.1:8000/stock/movimientos -H "Content-Type: application/json" -d "{\"producto_id\":5,\"tipo\":\"AJUSTE\",\"cantidad\":\"0\"}"`
   - Ajuste que dejaría stock negativo (`400 MD-STCK-002`):
     `curl.exe -i -X POST http://127.0.0.1:8000/stock/movimientos -H "Content-Type: application/json" -d "{\"producto_id\":6,\"tipo\":\"AJUSTE\",\"cantidad\":\"-99999\"}"`
   - Intento de borrado del kardex (`405 MD-STCK-003`):
     `curl.exe -i -X DELETE http://127.0.0.1:8000/stock/movimientos/1`
4. Ejecutar la suite automatizada:
   `pytest tests/test_stock.py -v`

## Resultado esperado
- Mensaje visible:
  - `GET /productos/5/stock-movimientos` devuelve el historial ordenado por `creado_en DESC`.
  - `POST /stock/movimientos` responde HTTP `201` con `stock_actual_resultante` actualizado atómicamente.
  - Cantidad `0` responde `422 MD-STCK-001`; saldo negativo responde `400 MD-STCK-002`; `DELETE` responde `405 MD-STCK-003`.
- Dónde verificar: Respuestas HTTP de `/productos/{id}/stock-movimientos`, `/stock/movimientos`, Swagger (`/docs`) y salida de `pytest tests/test_stock.py -v`.
- Código HTTP esperado: 200 / 201 / 400 (MD-STCK-002) / 405 (MD-STCK-003) / 422 (MD-STCK-001)
