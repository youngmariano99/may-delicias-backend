# 20. Seguimiento de Estados de Pedido/Pago y Listado Filtrado de Ventas (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (30 ventas sembradas distribuidas en `PENDIENTE`/`ENTREGADO`/`CANCELADO` y `PENDIENTE`/`SENA`/`PAGADO`).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Listar las 30 ventas sembradas en orden `creado_en DESC` y aplicar filtros combinados:
   `curl.exe -i http://127.0.0.1:8000/ventas`
   `curl.exe -i "http://127.0.0.1:8000/ventas?estado_pedido=PENDIENTE&estado_pago=SENA"`
   `curl.exe -i "http://127.0.0.1:8000/ventas?cliente_id=1"`
2. Actualizar estados operativos/pago de la venta `28` (`PENDIENTE`/`PENDIENTE`) manteniendo `total` y `clave_idempotencia` inmutables:
   `curl.exe -i -X PATCH http://127.0.0.1:8000/ventas/28/estado -H "Content-Type: application/json" -d "{\"estado_pago\":\"SENA\",\"medio_pago\":\"MERCADO_PAGO\",\"monto_sena\":\"5000.00\"}"`
3. Probar las validaciones de negocio:
   - `monto_sena > total` (`400 MD-VENT-004`):
     `curl.exe -i -X PATCH http://127.0.0.1:8000/ventas/28/estado -H "Content-Type: application/json" -d "{\"monto_sena\":\"999999.00\"}"`
   - Transición prohibida `CANCELADO -> ENTREGADO` sobre venta `30` (`400 MD-VENT-007`):
     `curl.exe -i -X PATCH http://127.0.0.1:8000/ventas/30/estado -H "Content-Type: application/json" -d "{\"estado_pedido\":\"ENTREGADO\"}"`
   - Intento de modificar `total` (`422 MD-CORE-001`):
     `curl.exe -i -X PATCH http://127.0.0.1:8000/ventas/28/estado -H "Content-Type: application/json" -d "{\"total\":\"1.00\"}"`
4. Confirmar inmutabilidad Append-Only verificando que no existe `DELETE /ventas/1`:
   `curl.exe -i -X DELETE http://127.0.0.1:8000/ventas/1`
5. Ejecutar la suite automatizada:
   `pytest tests/test_ventas.py -v`

## Resultado esperado
- Mensaje visible:
  - `GET /ventas` devuelve 30 ventas ordenadas por `creado_en DESC` y aplica filtros por fecha, estados y cliente.
  - `PATCH /ventas/28/estado` responde HTTP `200` sin alterar `total` ni `clave_idempotencia`.
  - `monto_sena > total` responde `400 MD-VENT-004` (`"El monto de la seña no puede superar el total del pedido."`).
  - `CANCELADO -> ENTREGADO` responde `400 MD-VENT-007` (`"Transición de estado de pedido no permitida."`).
  - `DELETE /ventas/1` responde HTTP `405 Method Not Allowed`.
- Dónde verificar: Respuestas HTTP de `/ventas`, `/ventas/{id}/estado`, Swagger (`/docs`) y salida de `pytest tests/test_ventas.py -v`.
- Código HTTP esperado: 200 / 400 (MD-VENT-004, MD-VENT-007) / 405 (DELETE) / 422
