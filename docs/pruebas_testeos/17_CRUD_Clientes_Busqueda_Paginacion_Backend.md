# 17. CRUD de Clientes con Búsqueda ILIKE, Paginación y Soft Delete (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (10 clientes sembrados: 9 activos con WhatsApp/notas + 1 desactivado `id=10`).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Listar los clientes activos y verificar paginación:
   `curl.exe -i "http://127.0.0.1:8000/clientes?skip=0&limit=4"`
2. Buscar por nombre parcial (`lucía`) y por fragmento de WhatsApp (`501002`), además de verificar exclusión de clientes desactivados (`Duplicado`):
   `curl.exe -i "http://127.0.0.1:8000/clientes?q=luc%C3%ADa"`
   `curl.exe -i "http://127.0.0.1:8000/clientes?q=501002"`
   `curl.exe -i "http://127.0.0.1:8000/clientes?q=Duplicado"`
3. Crear un nuevo cliente y actualizarlo parcialmente con `PATCH`:
   `curl.exe -i -X POST http://127.0.0.1:8000/clientes -H "Content-Type: application/json" -d "{\"nombre\":\"Romina Salgado\",\"whatsapp\":\"+54 9 2923 509988\",\"notas\":\"Sarmiento 123\"}"`
   `curl.exe -i -X PATCH http://127.0.0.1:8000/clientes/{id} -H "Content-Type: application/json" -d "{\"notas\":\"Retira por mostrador\"}"`
4. Aplicar Soft Delete (`DELETE /clientes/{id}`) y comprobar HTTP `204` y posterior `404 MD-CLIC-001` en `GET /clientes/{id}` sin afectar ventas históricas:
   `curl.exe -i -X DELETE http://127.0.0.1:8000/clientes/{id}`
   `curl.exe -i http://127.0.0.1:8000/clientes/{id}`
5. Ejecutar la suite automatizada:
   `pytest tests/test_clientes.py -v`

## Resultado esperado
- Mensaje visible:
  - `GET /clientes` retorna 9 activos (excluyendo `id=10`) y soporta paginación `skip`/`limit`.
  - `GET /clientes?q=` filtra por nombre o WhatsApp insensible a mayúsculas excluyendo registros con `eliminado_en IS NOT NULL`.
  - `DELETE /clientes/{id}` responde `204` preservando intactas las ventas históricas en `ventas`.
  - Consultar/editar/eliminar un cliente inexistente o desactivado responde HTTP `404` con `codigo: "MD-CLIC-001"` (`"El cliente seleccionado no existe o fue desactivado."`).
- Dónde verificar: Respuestas HTTP de `/clientes`, Swagger (`/docs`) y salida de `pytest tests/test_clientes.py -v`.
- Código HTTP esperado: 200 / 201 / 204 / 404 (MD-CLIC-001)
