# 19. Tests ACID de Ventas: Cliente Ocasional, Idempotencia (409) e Inmutabilidad Histórica (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados.
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Registrar un pedido con cliente ocasional (`cliente_id: null`, `cliente_ocasional_nombre` informado):
   `curl.exe -i -X POST http://127.0.0.1:8000/ventas -H "Content-Type: application/json" -d "{\"clave_idempotencia\":\"demo-ocasional-001\",\"cliente_id\":null,\"cliente_ocasional_nombre\":\"Carlos Mostrador\",\"canal_origen\":\"MOSTRADOR\",\"medio_pago\":\"EFECTIVO\",\"items\":[{\"producto_id\":1,\"cantidad\":\"1\"}]}"`
2. Reenviar exactamente la misma `clave_idempotencia` (`demo-ocasional-001` o `seed-venta-0001`) y verificar HTTP `409 MD-VENT-001`.
3. Subir el precio de un insumo (`PATCH /insumos/1`) y del producto (`PATCH /productos/1`), y consultar la venta anterior (`GET /ventas/{id}`) para comprobar que `precio_unitario` y `costo_unitario` permanecen congelados e inmutables.
4. Ejecutar la suite ACID con cobertura sobre `venta_service`:
   `pytest tests/test_ventas.py --cov=app.services.venta_service --cov-report=term-missing -v`

## Resultado esperado
- Mensaje visible:
  - Cliente ocasional responde HTTP `201` guardando `cliente_id: null` y `cliente_ocasional_nombre`.
  - Clave de idempotencia duplicada responde HTTP `409` con `codigo: "MD-VENT-001"` (`"Este pedido ya fue registrado anteriormente."`) sin duplicar venta ni descontar stock.
  - Subir el precio del insumo/producto no modifica `venta_items.precio_unitario` ni `costo_unitario` de ventas pasadas.
  - Stock insuficiente en el segundo ítem (`controla_stock=True`) responde HTTP `400` (`MD-VENT-003`) revirtiendo stock, venta, ítems y movimientos de stock.
- Dónde verificar: Respuestas HTTP de `POST /ventas`, `GET /ventas/{id}` y salida de `pytest tests/test_ventas.py -v`.
- Código HTTP esperado: 201 / 200 / 400 (MD-VENT-003) / 409 (MD-VENT-001)
