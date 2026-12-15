# 3. Core Backend: Configuración, Base de Datos, Logging Rotativo y X-Request-ID (Backend)

## Prerequisitos
- Entorno virtual `.venv` activado con dependencias instaladas (`pip install -r requirements.txt`).
- Archivo `.env` configurado en la raíz (copiado desde `.env.example` con `DATABASE_URL` y `CORS_ORIGINS` válidos).

## Pasos
1. Levantar el servidor FastAPI en modo desarrollo:
   `uvicorn app.main:app --reload`
2. Realizar una petición HTTP a `/health` (o `/docs`) inspeccionando los encabezados de respuesta:
   `curl.exe -i http://127.0.0.1:8000/health`
3. Realizar una segunda petición igual y comparar el encabezado `X-Request-ID` devuelto en ambas respuestas.
4. Abrir el archivo `logs/app.log` y buscar los valores de `X-Request-ID` obtenidos.
5. Ejecutar `pytest tests/test_core.py -v` para validar la carga de `Settings`, `pool_pre_ping=True`, `get_db()`, `RotatingFileHandler` y protección anti log-injection.

## Resultado esperado
- Mensaje visible: Cada respuesta incluye el header `x-request-id: <uuid>` con un valor único distinto por petición, y `logs/app.log` registra una línea estructurada con timestamp, nivel (`INFO`), `req=<uuid>`, módulo y estado HTTP (`200`).
- Dónde verificar: Encabezados HTTP de la respuesta (`X-Request-ID`), archivo `logs/app.log` y salida de `pytest tests/test_core.py -v`.
- Código HTTP esperado: 200
