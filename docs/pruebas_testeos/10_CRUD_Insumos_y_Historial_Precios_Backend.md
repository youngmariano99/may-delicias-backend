# 10. CRUD de Insumos y Registro Automático en Historial de Precios (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (8 insumos con `external_id` único y recetas activas sobre los insumos 1, 3, 4, 5, 6, 7).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Listar insumos activos:
   `curl.exe -i http://127.0.0.1:8000/insumos`
2. Intentar crear un insumo con `costo_reposicion` negativo (`"-10.00"`) para verificar rechazo Pydantic v2 (`MD-INSU-003`):
   `curl.exe -i -X POST http://127.0.0.1:8000/insumos -H "Content-Type: application/json" -d "{\"nombre\":\"Sal Fina\",\"unidad_medida\":\"kg\",\"costo_reposicion\":\"-10.00\"}"`
3. Crear un nuevo insumo válido con `proveedor_habitual_id: 3` y verificar que se creó el registro automático en `historial_precios_insumo`:
   `curl.exe -i -X POST http://127.0.0.1:8000/insumos -H "Content-Type: application/json" -d "{\"external_id\":\"TEST-MORRON-01\",\"nombre\":\"Morrón Rojo\",\"unidad_medida\":\"kg\",\"proveedor_habitual_id\":3,\"costo_reposicion\":\"3200.50\"}"`
4. Actualizar `costo_reposicion` vía `PATCH /insumos/{id}` a `"3650.00"` y verificar que se insertó una segunda fila en `historial_precios_insumo`.
5. Intentar desactivar un insumo vinculado a una receta activa (`DELETE /insumos/1`) y verificar rechazo `409 MD-INSU-005`.
6. Desactivar un insumo sin recetas activas (`DELETE /insumos/{id}`) y verificar `204` (Soft Delete) seguido de `GET /insumos/{id}` -> `404 MD-CORE-004`.
7. Ejecutar los tests de integración:
   `pytest tests/test_insumos.py -v`

## Resultado esperado
- Mensaje visible:
  - Costo negativo: HTTP `422` con `codigo: "MD-INSU-003"` (`"El costo de reposición no puede ser negativo."`).
  - `POST /insumos` (`201`) y `PATCH /insumos/{id}` con cambio de costo (`200`) registran automáticamente filas en `historial_precios_insumo` dentro de la misma transacción ACID.
  - `DELETE /insumos/1` responde HTTP `409` con `codigo: "MD-INSU-005"` (`"No se puede desactivar el insumo porque está vinculado a recetas activas."`).
- Dónde verificar: Respuestas HTTP de `/insumos`, tabla `historial_precios_insumo` en PostgreSQL y salida de `pytest tests/test_insumos.py -v`.
- Código HTTP esperado: 200 (GET/PATCH) / 201 (POST) / 204 (DELETE libre) / 409 (MD-INSU-001, MD-INSU-005) / 404 (MD-CORE-004, MD-INSU-002) / 422 (MD-INSU-003)
