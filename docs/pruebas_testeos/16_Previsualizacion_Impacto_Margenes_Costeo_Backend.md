# 16. Previsualización de Impacto en Márgenes y Tests de Precisión Decimal (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (Insumo 1 `Carne Picada Especial` a `9500.00`, Producto 1 `Docena Empanadas de Carne` con receta Nivel 2 y rinde 4).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Simular un aumento del 15% en `Carne Picada Especial` (`9500.00 -> 10925.00`) sin persistir cambios:
   `curl.exe -i "http://127.0.0.1:8000/insumos/1/productos-afectados?nuevo_costo=10925.00"`
2. Verificar que el costo real del insumo 1 en BD sigue intacto en `9500.00`:
   `curl.exe -i http://127.0.0.1:8000/insumos/1`
3. Simular aumento en `Queso Muzzarella` (`id=4`, usado en Empanadas J&Q Nivel 2 y Tarta J&Q Nivel 1):
   `curl.exe -i "http://127.0.0.1:8000/insumos/4/productos-afectados?nuevo_costo=12000.00"`
4. Probar validaciones de error (`nuevo_costo` negativo `422 MD-INSU-003` e insumo inexistente `404 MD-CORE-004`):
   `curl.exe -i "http://127.0.0.1:8000/insumos/1/productos-afectados?nuevo_costo=-10"`
   `curl.exe -i "http://127.0.0.1:8000/insumos/999999/productos-afectados?nuevo_costo=1000"`
5. Ejecutar la suite de precisión con reporte de cobertura 100% sobre `costeo_service`:
   `pytest tests/test_costeo.py --cov=app.services.costeo_service --cov-report=term-missing -v`

## Resultado esperado
- Mensaje visible:
  - Aumento +15% en Insumo 1 devuelve para Producto 1 (`EMP-CAR-12`): `costo_actual: "7681.99"`, `costo_proyectado: "8520.22"`, `diferencia_costo: "838.23"`, `margen_actual_pct: "47.02"`, `margen_proyectado_pct: "41.24"`, sin modificar `insumos`.
  - `nuevo_costo` negativo responde HTTP `422` con `codigo: "MD-INSU-003"`.
  - Insumo inexistente responde HTTP `404` con `codigo: "MD-CORE-004"`.
  - `pytest tests/test_costeo.py --cov=app.services.costeo_service` alcanza **100%** de cobertura y verifica ausencia total de `float`.
- Dónde verificar: Respuestas HTTP de `/insumos/{id}/productos-afectados`, Swagger (`/docs`) y salida de `pytest --cov`.
- Código HTTP esperado: 200 (previsualización) / 404 (MD-CORE-004) / 422 (MD-INSU-003)
