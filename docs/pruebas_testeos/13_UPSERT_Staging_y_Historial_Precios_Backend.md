# 13. Proceso Transaccional UPSERT de Staging y Actualización de Historial (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados.
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Intentar procesar el lote sembrado con la fila inválida (`PRECIO_INVALIDO`) para verificar el bloqueo preventivo:
   `curl.exe -i -X POST http://127.0.0.1:8000/insumos/staging/procesar`
2. Limpiar la fila inválida en PostgreSQL (dejando los 3 registros limpios con 2 `external_id` existentes y 1 nuevo) o ingestar un lote limpio de 3 filas en una tabla `staging_precios_proveedor` vacía:
   `DELETE FROM staging_precios_proveedor WHERE precio_raw = 'PRECIO_INVALIDO';`
3. Ejecutar el procesamiento transaccional `UPSERT`:
   `curl.exe -i -X POST http://127.0.0.1:8000/insumos/staging/procesar`
4. Verificar que `staging_precios_proveedor` quedó vacío, que los insumos existentes se actualizaron, el nuevo se creó y el historial registró las variaciones:
   `curl.exe -i http://127.0.0.1:8000/insumos/staging`
   `curl.exe -i http://127.0.0.1:8000/insumos`
   `curl.exe -i http://127.0.0.1:8000/insumos/1/historial-precios`
5. Re-ingestar exactamente el mismo lote de 3 filas vía `POST /insumos/staging` y volver a ejecutar `POST /insumos/staging/procesar` para comprobar idempotencia (0 duplicados, `sin_cambios: 3`).
6. Ejecutar la suite automatizada:
   `pytest tests/test_staging.py -v`

## Resultado esperado
- Mensaje visible:
  - Con fila inválida: HTTP `400` con `codigo: "MD-INSU-004"` (`"Se detectaron filas con precios inválidos en el archivo importado."`).
  - Con lote limpio de 3 filas: HTTP `200` con `total_procesadas: 3`, `creados: 1`, `actualizados: 2`, `historial_registrado: 3`, `filas_staging_limpiadas: 3`.
  - Al re-ejecutar el mismo lote: HTTP `200` con `creados: 0`, `actualizados: 0`, `sin_cambios: 3`, `historial_registrado: 0`, sin duplicar insumos en PostgreSQL.
- Dónde verificar: Respuestas HTTP de `POST /insumos/staging/procesar`, `GET /insumos/staging`, `GET /insumos`, `GET /insumos/1/historial-precios`, Swagger (`/docs`) y salida de `pytest tests/test_staging.py -v`.
- Código HTTP esperado: 200 (procesamiento exitoso e idempotente) / 400 (MD-INSU-004 con lote inválido)
