# 8. CRUD Completo de Categorías con Validación ON DELETE RESTRICT (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (3 categorías activas: `Empanadas`, `Tartas`, `Bebidas`, y 1 desactivada: ID `4`).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Listar categorías activas:
   `curl.exe -i http://127.0.0.1:8000/categorias`
2. Intentar crear una categoría con nombre duplicado (`Empanadas`):
   `curl.exe -i -X POST http://127.0.0.1:8000/categorias -H "Content-Type: application/json" -d "{\"nombre\":\"Empanadas\"}"`
3. Crear una categoría nueva sin productos asociados:
   `curl.exe -i -X POST http://127.0.0.1:8000/categorias -H "Content-Type: application/json" -d "{\"nombre\":\"Pizzas Artesanales\"}"`
4. Intentar desactivar una categoría con productos activos (`id=1`, `Empanadas`):
   `curl.exe -i -X DELETE http://127.0.0.1:8000/categorias/1`
5. Desactivar la categoría recién creada sin productos (reemplazar `{id}`):
   `curl.exe -i -X DELETE http://127.0.0.1:8000/categorias/{id}`
6. Verificar que dejó de aparecer en `GET /categorias` y ejecutar los tests:
   `pytest tests/test_categorias.py -v`

## Resultado esperado
- Mensaje visible:
  - Nombre duplicado en `POST /categorias`: HTTP `409` con `codigo: "MD-PROD-003"` (`"Ya existe una categoría con ese nombre."`).
  - `DELETE /categorias/1` (con productos activos): HTTP `409` con `codigo: "MD-PROD-004"` (`"No se puede desactivar la categoría porque tiene productos activos asociados."`).
  - `DELETE /categorias/{id}` (sin productos): HTTP `204` aplicando Soft Delete (`eliminado_en IS NOT NULL`) y excluyéndola de `GET /categorias`.
- Dónde verificar: Respuestas HTTP de `/categorias`, tabla `categorias` en PostgreSQL y salida de `pytest tests/test_categorias.py -v`.
- Código HTTP esperado: 200 (GET/PATCH) / 201 (POST) / 204 (DELETE sin productos) / 409 (MD-PROD-003 y MD-PROD-004) / 404 (MD-CORE-004)
