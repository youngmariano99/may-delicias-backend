# 4. Endpoint GET /health, CORS y Manejador Global de Excepciones OWASP (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado y PostgreSQL corriendo localmente.
- Archivo `.env` configurado con `DATABASE_URL` y `CORS_ORIGINS=http://localhost:3000`.

## Pasos
1. Levantar la API:
   `uvicorn app.main:app --reload`
2. Probar salud con BD operativa:
   `curl.exe -i http://127.0.0.1:8000/health`
3. Probar preflight CORS desde origen permitido (`http://localhost:3000`) y desde origen no autorizado (`https://otro-sitio.com`):
   `curl.exe -i -X OPTIONS http://127.0.0.1:8000/health -H "Origin: http://localhost:3000" -H "Access-Control-Request-Method: GET"`
4. Probar error de validación Pydantic enviando payload inválido a `POST /productos`:
   `curl.exe -i -X POST http://127.0.0.1:8000/productos -H "Content-Type: application/json" -d "{\"sku\":\"\"}"`
5. Ejecutar la suite automatizada (incluye simulación de BD caída `503 MD-CORE-002` y excepción no controlada `500 MD-CORE-003`):
   `pytest tests/test_health.py tests/test_core.py -v`

## Resultado esperado
- Mensaje visible:
  - `GET /health` activo: `{"status":"ok","database":"connected","app_env":"development"}`.
  - `GET /health` con BD caída: `{"error":{"codigo":"MD-CORE-002","mensaje":"El servicio no puede conectarse con la base de datos en este momento.","request_id":"..."},"status":"error","database":"disconnected"}` sin credenciales ni stack traces.
  - Payload inválido: `{"error":{"codigo":"MD-CORE-001","mensaje":"Algunos datos ingresados no son válidos. Revisá los campos marcados.","request_id":"...","campos":[...]}}`.
  - CORS devuelve `access-control-allow-origin: http://localhost:3000` únicamente para orígenes configurados.
- Dónde verificar: Respuesta HTTP de `http://127.0.0.1:8000/health`, `POST /productos`, `logs/app.log` y salida de `pytest tests/test_health.py tests/test_core.py -v`.
- Código HTTP esperado: 200 (health activo) / 503 (BD caída) / 422 (validación) / 500 (error no controlado)
