# 24. Tablero de Control: Reportes Resumen Financiero y Ranking de Productos (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (30 ventas con `costo_unitario` congelado, 2 notas de crédito y 8 compras en los últimos 30 días).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Consultar el resumen financiero del período (últimos 30 días por defecto o especificando `desde` y `hasta`):
   `curl.exe -i http://127.0.0.1:8000/reportes/resumen`
   `curl.exe -i "http://127.0.0.1:8000/reportes/resumen?desde=2026-11-01&hasta=2026-12-31"`
2. Consultar el ranking de productos ordenado por margen (`margen`) y por volumen (`volumen`):
   `curl.exe -i "http://127.0.0.1:8000/reportes/ranking?desde=2026-11-01&hasta=2026-12-31&ordenar_por=margen"`
   `curl.exe -i "http://127.0.0.1:8000/reportes/ranking?desde=2026-11-01&hasta=2026-12-31&ordenar_por=volumen"`
3. Probar validación de rango de fechas inválido (`desde > hasta` -> `422 MD-CORE-001`):
   `curl.exe -i "http://127.0.0.1:8000/reportes/resumen?desde=2026-12-31&hasta=2026-01-01"`
4. Ejecutar la suite automatizada validando cuadratura exacta y ausencia de duplicación por cardinalidad:
   `pytest tests/test_reportes.py -v`

## Resultado esperado
- Mensaje visible:
  - `GET /reportes/resumen` devuelve en `Decimal`: `ventas_brutas`, `total_notas_credito`, `ventas_cobradas_netas` (descontando notas de crédito), `saldo_pendiente_cobro`, `costo_historico_vendido` (sobre `venta_items.costo_unitario` congelado), `total_compras`, `ganancia_bruta_historica` y `ganancia_neta_estimada`.
  - `GET /reportes/ranking` devuelve los productos ordenados por `margen_total` o `unidades_vendidas` excluyendo pedidos `CANCELADO`.
  - Rango inválido (`desde > hasta`) responde HTTP `422 MD-CORE-001`.
- Dónde verificar: Respuestas HTTP de `/reportes/resumen` y `/reportes/ranking`, Swagger (`/docs`) y salida de `pytest tests/test_reportes.py -v`.
- Código HTTP esperado: 200 / 422 (rango inválido)
