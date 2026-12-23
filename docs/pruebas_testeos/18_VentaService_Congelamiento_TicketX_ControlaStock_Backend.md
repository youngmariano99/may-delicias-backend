# 18. VentaService ACID: Congelamiento Histórico, TICKET_X y Control de Stock Opcional (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (30 ventas sembradas combinando producto 1 con `controla_stock=FALSE` y producto 5 con `controla_stock=TRUE`).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Registrar una venta sin `tipo_comprobante` combinando Producto 1 (`controla_stock=FALSE`, `stock_actual=0`) y Producto 5 (`controla_stock=TRUE`):
   `curl.exe -i -X POST http://127.0.0.1:8000/ventas -H "Content-Type: application/json" -d "{\"clave_idempotencia\":\"demo-venta-001\",\"cliente_id\":1,\"medio_pago\":\"MERCADO_PAGO\",\"estado_pago\":\"PAGADO\",\"items\":[{\"producto_id\":1,\"cantidad\":\"1\"},{\"producto_id\":5,\"cantidad\":\"2\"}]}"`
2. Verificar compatibilidad ARCA enviando `tipo_comprobante: "FACTURA_B"`:
   `curl.exe -i -X POST http://127.0.0.1:8000/ventas -H "Content-Type: application/json" -d "{\"clave_idempotencia\":\"demo-arca-001\",\"tipo_comprobante\":\"FACTURA_B\",\"medio_pago\":\"EFECTIVO\",\"items\":[{\"producto_id\":1,\"cantidad\":\"1\"}]}"`
3. Reenviar `demo-venta-001` para validar idempotencia (`409 MD-VENT-001`) y probar una venta con cantidad `99999` sobre Producto 5 (`controla_stock=TRUE`) para validar rollback (`400 MD-VENT-003`).
4. Ejecutar la suite completa del repositorio (ahora 100% en verde):
   `pytest -v`

## Resultado esperado
- Mensaje visible:
  - Venta por defecto responde HTTP `201` con `tipo_comprobante: "TICKET_X"`, `base_imponible: "21500.00"`, `iva_21: "0.00"`, `items` con `costo_unitario` congelado (`"7681.99"` para Empanadas de Carne y `"2100.00"` para Coca-Cola), descuento de stock solo en Producto 5 y movimiento `SALIDA` en `movimientos_stock`.
  - Venta con `FACTURA_B` desglosa `base_imponible: "11983.47"` e `iva_21: "2516.53"` (`base_imponible + iva_21 == total`).
  - Idempotencia duplicada responde `409 MD-VENT-001` y falta de stock responde `400 MD-VENT-003` con rollback ACID.
- Dónde verificar: Respuestas HTTP de `POST /ventas`, `GET /ventas/{id}`, `GET /productos/{id}`, Swagger (`/docs`) y salida de `pytest -v`.
- Código HTTP esperado: 201 / 200 / 400 (MD-VENT-003) / 409 (MD-VENT-001)
