# 7. CRUD Completo de Proveedores con Soft Delete (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (contiene 3 proveedores activos y el ID `4` desactivado).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Listar proveedores activos:
   `curl.exe -i http://127.0.0.1:8000/proveedores`
2. Crear un nuevo proveedor:
   `curl.exe -i -X POST http://127.0.0.1:8000/proveedores -H "Content-Type: application/json" -d "{\"nombre\":\"Molino del Sur SA\",\"contacto\":\"+54 9 2923 512345\",\"rubro\":\"Harinas\",\"notas\":\"Entrega miércoles\"}"`
3. Editar parcialmente el proveedor creado (reemplazar `{id}` por el ID devuelto):
   `curl.exe -i -X PATCH http://127.0.0.1:8000/proveedores/{id} -H "Content-Type: application/json" -d "{\"notas\":\"Entrega miércoles y viernes\"}"`
4. Desactivar el proveedor mediante Soft Delete:
   `curl.exe -i -X DELETE http://127.0.0.1:8000/proveedores/{id}`
5. Consultar el proveedor recién desactivado y el proveedor inactivo del seed (`id=4`):
   `curl.exe -i http://127.0.0.1:8000/proveedores/{id}`
   `curl.exe -i http://127.0.0.1:8000/proveedores/4`
6. Ejecutar la suite de integración:
   `pytest tests/test_proveedores.py -v`

## Resultado esperado
- Mensaje visible:
  - `GET /proveedores` devuelve solo los proveedores activos (excluyendo `Proveedor Inactivo SRL`).
  - `POST /proveedores` devuelve el proveedor creado (`201`).
  - `PATCH /proveedores/{id}` devuelve el proveedor actualizado (`200`).
  - `DELETE /proveedores/{id}` responde vacío (`204`) y marca `eliminado_en` en PostgreSQL sin borrar la fila físicamente.
  - `GET`/`PATCH` sobre IDs inexistentes o desactivados retornan `{"error":{"codigo":"MD-CORE-004","mensaje":"El registro solicitado no existe o fue desactivado.","request_id":"..."}}`.
- Dónde verificar: Respuestas HTTP de `/proveedores`, tabla `proveedores` en PostgreSQL y salida de `pytest tests/test_proveedores.py -v`.
- Código HTTP esperado: 200 (GET/PATCH) / 201 (POST) / 204 (DELETE) / 404 (MD-CORE-004)
