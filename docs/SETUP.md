# SETUP.md — Guía de Inicialización y CI/CD (SistemaDeGestionGastronomico / May Delicias)

> **Stack:** Backend (`Python 3.13` + `FastAPI` + `SQLAlchemy 2.0` + `Pydantic v2` + `PostgreSQL 15+`) | Frontend (`Next.js` + `TypeScript` + `Tailwind CSS` + `npm`) | Infra (`Docker` + `docker-compose` + `GitHub Actions`).

---

## 1. Comandos de Inicialización Base

Ejecutá estos comandos desde el directorio padre donde quieras crear el repositorio del proyecto:

```bash
# 1. Crear repositorio raíz y estructura de carpetas
mkdir may-delicias && cd may-delicias
git init -b main
mkdir -p backend/app/{core,models,schemas,repositories,services,routers} backend/db backend/tests backend/logs docs .github/workflows

# 2. Inicializar entorno virtual Python 3.13 en backend/
cd backend
python3.13 -m venv .venv
source .venv/bin/activate  # En Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
cd ..

# 3. Inicializar Frontend Next.js (Latest Stable) con TypeScript, Tailwind, ESLint y App Router usando npm
npx create-next-app@latest frontend \
  --ts \
  --tailwind \
  --eslint \
  --app \
  --src-dir \
  --import-alias "@/*" \
  --use-npm \
  --yes
```

---

## 2. Instalación de Dependencias del Stack

### Backend (`backend/` — con `.venv` activado)

```bash
cd backend

# Dependencias de Producción (dependencies)
pip install fastapi "uvicorn[standard]" sqlalchemy psycopg2-binary pydantic pydantic-settings python-dotenv

# Dependencias de Desarrollo y Testing (devDependencies)
pip install pytest pytest-cov httpx ruff

# Generar archivos de dependencias separados
pip freeze | grep -iE "^(fastapi|uvicorn|sqlalchemy|psycopg2-binary|pydantic|pydantic-settings|python-dotenv|starlette|anyio|typing_extensions|annotated-types|greenlet)==" > requirements.txt
pip freeze | grep -iE "^(pytest|pytest-cov|httpx|ruff)==" > requirements-dev.txt
```

### Frontend (`frontend/` — usando `npm`)

```bash
cd frontend

# Dependencias de Producción (dependencies)
npm install lucide-react

# Dependencias de Desarrollo (devDependencies)
npm install -D prettier prettier-plugin-tailwindcss
```

---

## 3. Configuración de Herramientas de Desarrollo

### 3.1 `backend/pyproject.toml` (Ruff + Pytest)
```toml
[tool.ruff]
target-version = "py313"
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]
ignore = ["B008"] # Permite Depends() en firmas de FastAPI

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
addopts = "-v --tb=short"
```

### 3.2 `backend/.env.example` (Plantilla sin secretos)
```env
DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/may_delicias
CORS_ORIGINS=http://localhost:3000
LOG_LEVEL=INFO
ENVIRONMENT=development
```

### 3.3 `frontend/tsconfig.json` (Tipado Estático Estricto)
```json
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["dom", "dom.iterable", "esnext"],
    "allowJs": false,
    "skipLibCheck": true,
    "strict": true,
    "noEmit": true,
    "esModuleInterop": true,
    "module": "esnext",
    "moduleResolution": "bundler",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "jsx": "preserve",
    "incremental": true,
    "noUncheckedIndexedAccess": true,
    "plugins": [{ "name": "next" }],
    "paths": {
      "@/*": ["./src/*"]
    }
  },
  "include": ["next-env.d.ts", "**/*.ts", "**/*.tsx", ".next/types/**/*.ts"],
  "exclude": ["node_modules"]
}
```

### 3.4 `frontend/eslint.config.mjs` (ESLint Flat Config)
```js
import { dirname } from "path";
import { fileURLToPath } from "url";
import { FlatCompat } from "@eslint/eslintrc";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const compat = new FlatCompat({
  baseDirectory: __dirname,
});

const eslintConfig = [
  ...compat.extends("next/core-web-vitals", "next/typescript"),
  {
    rules: {
      "@typescript-eslint/no-unused-vars": ["error", { argsIgnorePattern: "^_" }],
      "@typescript-eslint/no-explicit-any": "error",
    },
  },
];

export default eslintConfig;
```

### 3.5 `frontend/prettier.config.mjs`
```js
/** @type {import("prettier").Config} */
const config = {
  semi: true,
  singleQuote: false,
  tabWidth: 2,
  trailingComma: "es5",
  plugins: ["prettier-plugin-tailwindcss"],
};

export default config;
```

### 3.6 `backend/Dockerfile` (Multi-Stage + Usuario Non-Root)
```dockerfile
# --- Stage 1: Builder ---
FROM python:3.13-slim AS builder

WORKDIR /build
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends gcc libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir --upgrade pip \
    && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

# --- Stage 2: Runtime ---
FROM python:3.13-slim AS runtime

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

RUN apt-get update && apt-get install -y --no-install-recommends libpq5 curl \
    && rm -rf /var/lib/apt/lists/* \
    && addgroup --system appgroup && adduser --system --ingroup appgroup appuser

COPY --from=builder /opt/venv /opt/venv
COPY --chown=appuser:appgroup app ./app
COPY --chown=appuser:appgroup db ./db

RUN mkdir -p /app/logs && chown -R appuser:appgroup /app/logs

USER appuser
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 3.7 `docker-compose.yml` (Raíz del proyecto)
```yaml
services:
  db:
    image: postgres:15-alpine
    container_name: may_delicias_db
    restart: unless-stopped
    environment:
      POSTGRES_USER: ${POSTGRES_USER:-postgres}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-postgres}
      POSTGRES_DB: ${POSTGRES_DB:-may_delicias}
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backend/db/01_schema.sql:/docker-entrypoint-initdb.d/01_schema.sql:ro
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres -d may_delicias"]
      interval: 5s
      timeout: 5s
      retries: 10

  api:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: may_delicias_api
    restart: unless-stopped
    env_file:
      - ./backend/.env
    environment:
      DATABASE_URL: postgresql+psycopg2://${POSTGRES_USER:-postgres}:${POSTGRES_PASSWORD:-postgres}@db:5432/${POSTGRES_DB:-may_delicias}
    ports:
      - "8000:8000"
    depends_on:
      db:
        condition: service_healthy

volumes:
  postgres_data:
```

### 3.8 `.gitignore` (Raíz del proyecto)
```gitignore
# Entornos y secretos
.env
*.env.local
backend/.venv/
backend/__pycache__/
backend/.pytest_cache/
backend/.ruff_cache/
backend/logs/*.log

# Frontend
frontend/node_modules/
frontend/.next/
frontend/out/

# Sistema
.DS_Store
Thumbs.db
```

---

## 4. Estructura de Carpetas Recomendada

```text
may-delicias/
├── .github/workflows/        # Pipelines de CI/CD en GitHub Actions
├── docs/                     # Documentación viva (SCHEMA, SITEMAP, ROLES, SEED, ERRORS, SETUP)
├── docker-compose.yml        # Orquestación local de PostgreSQL 15 y API FastAPI
├── backend/
│   ├── app/
│   │   ├── core/             # Configuración (.env), conexión BD (SQLAlchemy 2.0) y logging rotativo
│   │   ├── models/           # Modelos ORM SQLAlchemy 2.0 mapeados a PostgreSQL
│   │   ├── schemas/          # DTOs Pydantic v2 (Create, Update, Response con Decimal)
│   │   ├── repositories/     # Consultas SQL parametrizadas y filtros Soft Delete
│   │   ├── services/         # Lógica de negocio, Batch Costing y transacciones ACID
│   │   ├── routers/          # Endpoints REST y mapeo de excepciones a HTTP
│   │   └── main.py           # Punto de entrada FastAPI, CORS, middleware request_id y /health
│   ├── db/                   # Scripts SQL versionados (01_schema.sql, 02_seed.sql)
│   ├── tests/                # Suite pytest con conftest.py (aislamiento savepoint + rollback)
│   ├── logs/                 # Archivos rotativos de log (ignorado en Git)
│   ├── Dockerfile            # Build multi-stage optimizado con usuario non-root
│   ├── pyproject.toml        # Configuración de Ruff y pytest
│   ├── requirements.txt      # Dependencias productivas fijadas
│   └── requirements-dev.txt  # Dependencias de linting y testing
└── frontend/
    ├── src/
    │   ├── app/              # Rutas App Router alineadas al SITEMAP (/, /pedidos, /productos, etc.)
    │   ├── components/       # Componentes reutilizables bajo Diseño Suizo (Dark Mode WCAG AA)
    │   └── lib/              # Cliente HTTP tipado hacia FastAPI y manejo de códigos MD-XXXX-NNN
    ├── eslint.config.mjs     # Configuración ESLint Flat Config
    ├── prettier.config.mjs   # Formateo consistente con soporte Tailwind
    └── tsconfig.json         # Configuración TypeScript estricta
```

---

## 5. Pipeline de CI/CD (GitHub Actions)

Crear el archivo `.github/workflows/ci.yml`:

```yaml
name: CI — May Delicias

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  backend-ci:
    name: Backend (Lint + Pytest + PostgreSQL 15)
    runs-on: ubuntu-latest

    services:
      postgres:
        image: postgres:15-alpine
        env:
          POSTGRES_USER: postgres
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: may_delicias_test
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
      - name: Checkout código
        uses: actions/checkout@v4

      - name: Configurar Python 3.13 con caché pip
        uses: actions/setup-python@v5
        with:
          python-version: "3.13"
          cache: "pip"
          cache-dependency-path: |
            backend/requirements.txt
            backend/requirements-dev.txt

      - name: Instalar dependencias Backend
        working-directory: backend
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt -r requirements-dev.txt

      - name: Lint y formato (Ruff)
        working-directory: backend
        run: ruff check .

      - name: Aplicar esquema y seed en PostgreSQL de prueba
        working-directory: backend
        env:
          PGPASSWORD: postgres
        run: |
          psql -h localhost -U postgres -d may_delicias_test -f db/01_schema.sql
          psql -h localhost -U postgres -d may_delicias_test -f db/02_seed.sql

      - name: Ejecutar tests de integración (pytest)
        working-directory: backend
        env:
          DATABASE_URL: postgresql+psycopg2://postgres:postgres@localhost:5432/may_delicias_test
          CORS_ORIGINS: http://localhost:3000
          ENVIRONMENT: test
        run: pytest -v --cov=app --cov-fail-under=70

  frontend-ci:
    name: Frontend (Lint + Type-Check + Build)
    runs-on: ubuntu-latest

    steps:
      - name: Checkout código
        uses: actions/checkout@v4

      - name: Configurar Node.js LTS con caché npm
        uses: actions/setup-node@v4
        with:
          node-version: "22"
          cache: "npm"
          cache-dependency-path: frontend/package-lock.json

      - name: Instalar dependencias Frontend
        working-directory: frontend
        run: npm ci

      - name: Lint (ESLint)
        working-directory: frontend
        run: npm run lint

      - name: Verificación de tipos (TypeScript)
        working-directory: frontend
        run: npx tsc --noEmit

      - name: Compilar Build de producción
        working-directory: frontend
        env:
          NEXT_PUBLIC_API_URL: http://localhost:8000
        run: npm run build
```

---

## 6. Comando de Verificación Final

Ejecutá este bloque en local antes de hacer tu primer `git push` para validar que tanto el backend como el frontend pasarán el pipeline de CI sin errores:

```bash
# Verificación Backend (con .venv activado)
(cd backend && ruff check . && pytest -v) && \
# Verificación Frontend
(cd frontend && npm run lint && npx tsc --noEmit && npm run build)
```