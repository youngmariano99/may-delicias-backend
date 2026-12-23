# 14. Recetas Progresivas Nivel 1 y Nivel 2 (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (9 registros semilla en `receta_insumos`: empanadas en Nivel 2 con merma y tarta en Nivel 1 con `cantidad_tanda NULL`).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Consultar la receta Nivel 2 de Empanadas de Carne (`id=1`) y la receta Nivel 1 de Tarta Jamón y Queso (`id=4`):
   `curl.exe -i http://127.0.0.1:8000/productos/1/receta`
   `curl.exe -i http://127.0.0.1:8000/productos/4/receta`
2. Vincular un insumo en Nivel 1 (`cantidad_tanda: null`) al producto 3 (`Docena Empanadas de Pollo`):
   `curl.exe -i -X POST http://127.0.0.1:8000/productos/3/receta -H "Content-Type: application/json" -d "{\"insumo_id\":2,\"cantidad_tanda\":null}"`
3. Evolucionar el renglón creado a Nivel 2 cargando `cantidad_tanda` y `merma_pct`:
   `curl.exe -i -X PATCH http://127.0.0.1:8000/productos/3/receta/2 -H "Content-Type: application/json" -d "{\"cantidad_tanda\":\"1.7500\",\"merma_pct\":\"12.50\"}"`
4. Probar validaciones de negocio (insumo duplicado `409 MD-PROD-005` y merma `>= 100` `422 MD-PROD-006`):
   `curl.exe -i -X POST http://127.0.0.1:8000/productos/1/receta -H "Content-Type: application/json" -d "{\"insumo_id\":1}"`
   `curl.exe -i -X PATCH http://127.0.0.1:8000/productos/3/receta/2 -H "Content-Type: application/json" -d "{\"merma_pct\":\"100\"}"`
5. Desvincular el insumo de prueba:
   `curl.exe -i -X DELETE http://127.0.0.1:8000/productos/3/receta/2`
6. Ejecutar la suite automatizada:
   `pytest tests/test_recetas.py -v`

## Resultado esperado
- Mensaje visible:
  - `POST /productos/3/receta` con `cantidad_tanda: null` devuelve HTTP `201` con `nivel: 1`.
  - `PATCH /productos/3/receta/2` devuelve HTTP `200` con `nivel: 2`, `cantidad_tanda: "1.7500"` y `merma_pct: "12.50"`.
  - Duplicado devuelve HTTP `409` con `codigo: "MD-PROD-005"` (`"El insumo ya forma parte de la receta de este producto."`).
  - Merma `< 0` o `>= 100` devuelve HTTP `422` con `codigo: "MD-PROD-006"` (`"La merma debe ser un porcentaje entre 0% y menor a 100%."`).
  - `DELETE /productos/3/receta/2` devuelve HTTP `204`.
- Dónde verificar: Respuestas HTTP de `/productos/{id}/receta`, Swagger (`/docs`) y salida de `pytest tests/test_recetas.py -v`.
- Código HTTP esperado: 200 / 201 / 204 / 409 (MD-PROD-005) / 422 (MD-PROD-006)
