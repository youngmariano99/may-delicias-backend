# Registro de Decisiones y Desvíos Técnicos — May Delicias

## [2026-12-18] Crear Dockerfile, docker-compose.yml y workflow .github/workflows/ci.yml
**Pedía:** Configurar `Dockerfile`, `docker-compose.yml` y `.github/workflows/ci.yml` siguiendo `docs/SETUP.md` (donde se ejemplifica estructura monorepo con subcarpeta `backend/`).
**Se hizo:** Se ubicaron `Dockerfile`, `.dockerignore`, `docker-compose.yml`, `pyproject.toml` y `requirements-dev.txt` en la raíz del repositorio y se configuró `.github/workflows/ci.yml` ejecutando los pasos desde la raíz (sin `working-directory: backend`), además de omitir el job `frontend-ci` hasta que exista la carpeta `frontend/`.
**Motivo:** El repositorio actual (`may-delicias-backend`) aloja `app/`, `db/`, `tests/` y `requirements.txt` directamente en la raíz y aún no contiene `frontend/`. Usar `context: ./backend` o `working-directory: backend` rompería inmediatamente el build de Docker y el pipeline de GitHub Actions.
