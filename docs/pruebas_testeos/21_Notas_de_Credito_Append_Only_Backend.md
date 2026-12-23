# 21. Módulo Notas de Crédito Append-Only y Validación de Saldo (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (2 registros semilla en `notas_credito`: devolución parcial de `$3.500` sobre venta 10 y anulación total de `$18.000` sobre venta 30).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Listar las 2 notas de crédito sembradas:
   `curl.exe -i http://127.0.0.1:8000/notas-credito`
2. Emitir una nota de crédito parcial sobre una venta existente (ej. venta 1) sin modificar la venta original:
   `curl.exe -i -X POST http://127.0.0.1:8000/notas-credito -H "Content-Type: application/json" -d "{\"venta_id\":1,\"monto\":\"3500.00\",\"motivo\":\"Devolución parcial\"}"`
3. Intentar emitir una nota de crédito que supere el saldo restante de la venta (ej. `monto: "999999.00"` sobre venta 1 o cualquier monto sobre venta 30 ya anulada al 100%):
   `curl.exe -i -X POST http://127.0.0.1:8000/notas-credito -H "Content-Type: application/json" -d "{\"venta_id\":30,\"monto\":\"100.00\",\"motivo\":\"Exceso de saldo\"}"`
4. Verificar inmutabilidad Append-Only intentando `DELETE /notas-credito/1` y `PATCH /notas-credito/1` (`405 Method Not Allowed`).
5. Ejecutar la suite automatizada:
   `pytest tests/test_notas_credito.py -v`

## Resultado esperado
- Mensaje visible:
  - Emisión válida responde HTTP `201` sin alterar ni eliminar el registro original de `ventas`.
  - Exceso de saldo (`SUM(notas_previas) + monto > ventas.total`) responde HTTP `400` con `codigo: "MD-VENT-006"` (`"El monto de la nota de crédito supera el saldo disponible de la venta."`).
  - `DELETE` / `PATCH` / `PUT` sobre `/notas-credito/{id}` responden HTTP `405`.
- Dónde verificar: Respuestas HTTP de `/notas-credito`, `GET /ventas/{id}`, Swagger (`/docs`) y salida de `pytest tests/test_notas_credito.py -v`.
- Código HTTP esperado: 201 / 200 / 400 (MD-VENT-006) / 405 (Append-Only)
