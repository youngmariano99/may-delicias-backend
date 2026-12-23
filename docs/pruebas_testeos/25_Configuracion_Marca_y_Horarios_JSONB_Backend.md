# 25. Configuración de Marca y Horarios JSONB sobre Registro Único id=1 (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL local activo con `db/01_schema.sql` y `db/02_seed.sql` aplicados (1 registro único `id=1` en `configuracion_marca` con `'May Delicias'`, `logo_url` y `horarios` JSONB).
- API levantada con `uvicorn app.main:app --reload`.

## Pasos
1. Consultar la configuración de marca actual (`id=1`):
   `curl.exe -i http://127.0.0.1:8000/configuracion/marca`
2. Actualizar parcialmente nombre comercial, logo y horarios válidos (`apertura < cierre`):
   `curl.exe -i -X PATCH http://127.0.0.1:8000/configuracion/marca -H "Content-Type: application/json" -d "{\"nombre_negocio\":\"May Delicias Rotisería\",\"horarios\":{\"lunes\":{\"abierto\":false},\"martes\":{\"abierto\":true,\"apertura\":\"09:30\",\"cierre\":\"14:30\"}}}"`
3. Probar horario inválido (`apertura` posterior a `cierre` -> `422 MD-CONF-002`):
   `curl.exe -i -X PATCH http://127.0.0.1:8000/configuracion/marca -H "Content-Type: application/json" -d "{\"horarios\":{\"martes\":{\"abierto\":true,\"apertura\":\"22:00\",\"cierre\":\"10:00\"}}}"`
4. Probar `POST /configuracion/marca` (`405`) y enviar `id: 2` en `PATCH` (`422`), y ejecutar:
   `pytest tests/test_configuracion.py -v`

## Resultado esperado
- Mensaje visible:
  - `GET /configuracion/marca` devuelve HTTP `200` con `id: 1`, `nombre_negocio`, `logo_url` y `horarios`.
  - `PATCH /configuracion/marca` con horarios válidos actualiza el registro único `id=1` (HTTP `200`).
  - `apertura >= cierre` o formato/día inválido devuelve HTTP `422` con `codigo: "MD-CONF-002"` (`"El formato de horarios de apertura y cierre no es válido."`).
- Dónde verificar: Respuestas HTTP de `/configuracion/marca`, Swagger (`/docs`) y salida de `pytest tests/test_configuracion.py -v`.
- Código HTTP esperado: 200 / 405 (POST/DELETE) / 422 (MD-CONF-002)
