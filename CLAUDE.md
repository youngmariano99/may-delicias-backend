# CLAUDE.md - Resumen Ejecutivo del Proyecto

## 1. Información General del Proyecto
- **Nombre:** SistemaDeGestionGastronomico
- **Descripción:** Sistema de gestión para un emprendimiento gastronómico. El cual el cliente necesita poder controlar la contabilidad, stock, clientes, tener datos trazables para la toma de decisión y a su vez tener una app para que le realicen pedidos.
- **Idioma Principal:** Español (Latinoamérica) para variables, funciones, parámetros y comentarios.

## 2. Stack Tecnológico Elegido
  - **Frontend:** Next.js, TypeScript, Tailwind
  - **Backend:** Python (3.13), FastAPI, Uvicorn, SQLAlchemy (2.0), Pydantic (2), pytest + httpx
  - **Base de Datos:** PostgreSQL 15+, psycopg2-binary
  - **Infraestructura:** Docker (Planificado), docker-compose (Planificado), GitHub Actions CI (Planificado), Vercel (Frontend)
  - **Seguridad:** Variables de entorno (.env + pydantic-settings), Consultas parametrizadas SQLAlchemy 2.0 (Anti SQLi), Errores sanitizados OWASP, JWT + bcrypt/argon2 + RBAC dueno/empleado (Planificado), CORS
  - **Integraciones:** ARCA WSAA/WSFEv1 (Preparación fiscal CAE/CAEA), WhatsApp Business (Flujo de pedidos), n8n (Automatización planificada)

## 3. Comandos Frecuentes
- `uvicorn app.main:app --reload`: Inicia el servidor FastAPI en modo desarrollo
- `pytest -v`: Ejecuta la suite de tests de integración con rollback aislado
- `docker-compose up --build`: Levanta el entorno contenedorizado (Planificado)

## 4. Reglas Críticas e Innegociables
- **estructura (monorepo):**
  * El repositorio utiliza estructura monorepo: el backend vive en `backend/` (`backend/app/`, `backend/db/`, `backend/tests/`) y el frontend en `frontend/` (`frontend/src/`). Toda ruta relativa del backlog (`app/...`, `db/...`, `tests/...`) debe interpretarse dentro de `backend/`.
- **seguridad:**
  * OWASP Básico (Consultas parametrizadas SQLAlchemy 2.0 anti SQLi, errores sanitizados)
  * Secretos en variables de entorno (.env + .env.example en .gitignore)
  * Autenticación JWT + hashing seguro (argon2/bcrypt) y RBAC simple (dueno/empleado)
  * CORS restringido por entorno
- **escalabilidad:**
  * Arquitectura en 3 Capas estricta (Routers -> Services -> Repositories)
  * Repository Pattern e Inyección de Dependencias (Depends de FastAPI)
  * Ciclo de vida de datos: Soft Delete en maestras y Append-Only en transaccionales
- **dx:**
  * KISS y YAGNI (Cero sobreingeniería)
  * Tipado Fuerte en Python (Type Hints obligatorios + Decimal para dinero + Ruff)
  * Idioma híbrido: dominio en español latinoamericano y términos técnicos estándar en inglés
  * Plantillas estandarizadas reutilizables (conexión BD, logging, conftest de tests)
- **testing:**
  * Tests de integración con pytest y rollback aislado por prueba (conftest.py)
  * 100% de cobertura en flujos críticos de plata, stock, idempotencia y notas de crédito
- **trazabilidad:**
  * Structured Logging con niveles (INFO/WARNING/ERROR), etiquetas de módulo y request_id
  * Logs rotativos en archivo (RotatingFileHandler) + endpoint GET /health
  * Auditoría temporal en BD con TIMESTAMPTZ (creado_en, actualizado_en, eliminado_en)
- **robustez:**
  * DTOs estrictos con Pydantic v2 (Create, Update, Response)
  * Transacciones ACID, descuento atómico de stock e idempotencia UNIQUE (HTTP 409)
  * Migraciones seguras con tablas Staging (VARCHAR) y external_id (UPSERT)
  * Excepciones de dominio mapeadas a códigos HTTP semánticos
- **devops:**
  * GitHub Flow (ramas cortas feat/fix, commits semánticos, Pull Requests)
  * Contenedorización con Docker y docker-compose
  * CI básico en GitHub Actions ejecutando pytest en cada PR

## 5. Índice de Documentación (Leer Bajo Demanda)
Antes de planificar o ejecutar una tarea compleja, lee el documento correspondiente en la carpeta `docs/`:
- **Base de Datos y Entidades:** Para crear tablas, modificar migraciones o consultar el modelo físico, lee `docs/SCHEMA.md`.
- **Rutas, Navegación y Flujos:** Para agregar vistas, controladores o consultar el mapa de rutas del sitio, lee `docs/SITEMAP.md`.
- **Roles, Accesos y RLS:** Para chequear permisos y políticas RLS de base de datos, lee `docs/ROLES.md`.
- **Estrategia de Datos Semilla:** Para sembrar fixtures o mock de pruebas locales, lee `docs/SEED.md`.
- **Diccionario de Excepciones:** Para verificar códigos de error estandarizados, lee `docs/ERRORS.md`.
- **Inicialización y CI/CD:** Para revisar pipelines, tsconfig, docker y scripts DevOps de inicio, lee `docs/SETUP.md`.
- **Requerimientos Funcionales y No Funcionales:** Para consultar el alcance del MVP, reglas de negocio y criterios de calidad, lee `docs/REQUERIMIENTOS.md`.
- **Backlog de Ingeniería:** Para ver el desglose de épicas, historias de usuario, checklists técnicos y criterios BDD, lee `docs/BACKLOG.md`.
- **Planificación de Sprints:** Para revisar la secuencia de entregas, dependencias y objetivos de cada sprint, lee `docs/SPRINTS.md`.

## 6. Guía de Comportamiento e Instrucciones de Handoff
1. **Cero Placeholders:** Todos los componentes generados deben incluir el código completo listo para producción.
2. **Estructura Modular:** Sigue rigurosamente la arquitectura limpia y convenciones descritas.
3. **Flujo de Handoff:** Al finalizar una tarea, responde con el resumen técnico y el checklist auto-tildado en el formato JSON requerido.
