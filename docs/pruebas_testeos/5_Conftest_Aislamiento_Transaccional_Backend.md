# 5. Aislamiento Transaccional con Pytest (Savepoint + Rollback) y Tests Base (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado con `pytest` y `httpx` instalados.
- PostgreSQL 15+ local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados.

## Pasos
1. Contar los registros iniciales en `categorias` antes de ejecutar los tests:
   `psql -U postgres -d may_delicias -c "SELECT COUNT(*) FROM categorias;"`
2. Ejecutar la suite base por primera vez:
   `pytest tests/test_health.py tests/test_core.py -v`
3. Ejecutar la suite base por segunda vez consecutiva:
   `pytest tests/test_health.py tests/test_core.py -v`
4. Volver a contar los registros en `categorias` y verificar que no exista `__test_aislamiento_savepoint__`:
   `psql -U postgres -d may_delicias -c "SELECT COUNT(*) FROM categorias WHERE nombre = '__test_aislamiento_savepoint__';"`

## Resultado esperado
- Mensaje visible: Todos los tests de `tests/test_health.py` y `tests/test_core.py` pasan en verde (`9 passed`) en ambas corridas consecutivas.
- Dónde verificar: Terminal `pytest` y tabla `categorias` en PostgreSQL (`0` registros residuales tras las ejecuciones; conteo total intacto).
- Código HTTP esperado: 200 (GET /health) / 503 (BD caída) / 422 (validación) / 500 (error no controlado)
