# 12. Carga a Staging de Precios de Proveedor y Validación de Lote (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (4 registros sembrados en `staging_precios_proveedor`, incluyendo espacios extra y 1 fila con `precio_raw='PRECIO_INVALIDO'`).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Consultar el estado y auditoría del lote sembrado actualmente en staging:
   `curl.exe -i http://127.0.0.1:8000/insumos/staging`
2. Intentar validar el lote sembrado (que contiene `'PRECIO_INVALIDO'`) previo al procesamiento:
   `curl.exe -i -X POST http://127.0.0.1:8000/insumos/staging/validar`
3. Ingestar un lote crudo nuevo con espacios extra y una fila inválida:
   `curl.exe -i -X POST http://127.0.0.1:8000/insumos/staging -H "Content-Type: application/json" -d "{\"filas\":[{\"external_id_raw\":\"  PROV-DEMO-01  \",\"nombre_raw\":\"  Harina 0000  \",\"precio_raw\":\"1450.50\",\"proveedor_raw\":\"Molino\"},{\"external_id_raw\":\"PROV-DEMO-02\",\"nombre_raw\":\"Sal\",\"precio_raw\":\"PRECIO_INVALIDO\",\"proveedor_raw\":\"Molino\"}]}"`
4. Ejecutar los tests de integración del módulo Staging:
   `pytest tests/test_staging.py -v`

## Resultado esperado
- Mensaje visible:
  - `GET /insumos/staging` devuelve `total_filas: 4`, `total_validas: 3` (con `external_id_limpio` y `nombre_limpio` normalizados mediante `TRIM` y `precio_decimal` en `Decimal`) y `total_observadas: 1` (`PROV-VER-01`).
  - `POST /insumos/staging/validar` devuelve HTTP `400` con `codigo: "MD-INSU-004"` y mensaje `"Se detectaron filas con precios inválidos en el archivo importado."` sin alterar `insumos`.
  - `POST /insumos/staging` devuelve HTTP `201` con las filas persistidas en `VARCHAR` y clasificadas en `filas_validas` y `filas_observadas`.
- Dónde verificar: Respuestas HTTP de `/insumos/staging` y `/insumos/staging/validar`, Swagger (`/docs`) y salida de `pytest tests/test_staging.py -v`.
- Código HTTP esperado: 200 (GET /insumos/staging) / 201 (POST /insumos/staging) / 400 (MD-INSU-004 en POST /insumos/staging/validar)
