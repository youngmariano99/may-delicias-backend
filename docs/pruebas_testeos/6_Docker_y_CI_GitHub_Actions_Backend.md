# 6. Contenedorización Docker, Docker Compose y Pipeline CI (Backend)

## Prerequisitos
- Docker Desktop en ejecución localmente (`docker info` responde sin error).
- Puerto `8000` (API) y puerto `5432` (PostgreSQL, o definir `POSTGRES_PORT=5433` si ya corre PostgreSQL local en 5432) libres.
- Entorno virtual `.venv` con `ruff` y `pytest` instalados (`pip install -r requirements-dev.txt`).

## Pasos
1. Validar linter Ruff localmente:
   `ruff check .`
2. Validar la sintaxis de Compose:
   `docker compose config --quiet`
3. Levantar contenedores PostgreSQL 15 y API FastAPI (Python 3.13):
   `docker compose up --build -d`
   *(Si ya tenés PostgreSQL local corriendo en el puerto 5432, ejecutá con `$env:POSTGRES_PORT=5433; docker compose up --build -d`.)*
4. Verificar estado saludable de ambos contenedores:
   `docker compose ps`
5. Verificar que `GET /health` responda `200 OK`:
   `curl.exe -i http://127.0.0.1:8000/health`
6. Confirmar que ni `.env` ni `.venv` existen dentro de la imagen final:
   `docker compose exec api ls -la /app`
7. Detener y limpiar contenedores al terminar:
   `docker compose down -v`
8. Abrir un Pull Request hacia `main` en GitHub y verificar la pestaña **Actions** (`CI — May Delicias Backend`).

## Resultado esperado
- Mensaje visible: `ruff check .` responde `All checks passed!`; `docker compose ps` muestra `may_delicias_db` y `may_delicias_api` en estado `healthy`; `GET /health` retorna `{"status":"ok","database":"connected","app_env":"development"}`; `/app` dentro del contenedor contiene únicamente `app/`, `db/` y `logs/` (sin `.env` ni `.venv`).
- Dónde verificar: Terminal (`docker compose ps`, `curl.exe`), `http://127.0.0.1:8000/health` y pestaña **Actions** del repositorio en GitHub.
- Código HTTP esperado: 200
