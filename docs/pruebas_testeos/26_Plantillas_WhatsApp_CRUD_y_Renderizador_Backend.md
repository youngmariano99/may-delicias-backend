# 26. Plantillas de WhatsApp (CRUD Soft Delete) y Renderizador de Variables Dinámicas (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (4 registros semilla en `plantillas_whatsapp`: 3 activas para `CONFIRMACION`, `LISTO`, `SENA` y 1 desactivada `id=4`).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Listar las 3 plantillas activas (excluyendo `id=4` desactivada):
   `curl.exe -i http://127.0.0.1:8000/plantillas-whatsapp`
2. Renderizar la plantilla 1 (`Confirmación de Pedido`) con datos de una venta real (`venta_id=2`) o datos directos:
   `curl.exe -i -X POST http://127.0.0.1:8000/plantillas-whatsapp/1/renderizar -H "Content-Type: application/json" -d "{\"venta_id\":2}"`
3. Probar creación (`POST /plantillas-whatsapp`), rechazo por nombre duplicado (`409 MD-CONF-001`), edición parcial (`PATCH`) y baja lógica (`DELETE` -> `204` y posterior `404 MD-CORE-004`).
4. Ejecutar la suite automatizada:
   `pytest tests/test_plantillas_whatsapp.py -v`

## Resultado esperado
- Mensaje visible:
  - `POST /plantillas-whatsapp/1/renderizar` reemplaza `{cliente}`, `{detalle}` y `{total}` devolviendo `mensaje_renderizado` listo para copiar y `whatsapp_url` (`https://wa.me/...`).
  - Nombre duplicado responde HTTP `409` con `codigo: "MD-CONF-001"` (`"Ya existe una plantilla de WhatsApp con ese nombre."`).
  - `DELETE /plantillas-whatsapp/{id}` responde HTTP `204` aplicando Soft Delete y la plantilla deja de aparecer en `GET /plantillas-whatsapp`.
- Dónde verificar: Respuestas HTTP de `/plantillas-whatsapp`, `/plantillas-whatsapp/{id}/renderizar`, Swagger (`/docs`) y salida de `pytest tests/test_plantillas_whatsapp.py -v`.
- Código HTTP esperado: 200 / 201 / 204 / 404 (MD-CORE-004) / 409 (MD-CONF-001)
