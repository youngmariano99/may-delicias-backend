# Estado y Avances del Proyecto — May Delicias Backend

> **Última actualización:** 2026-12-11  
> **Rama actual:** `feat/tests-api`  
> **Contexto:** Sistema single-tenant de gestión gastronómica (stock, recetas con merma, ventas, caja, control de costos y preparación fiscal ARCA 2026).

---

## 1. Arquitectura Utilizada

El backend está estructurado siguiendo una **Arquitectura en 3 Capas** estricta con separación de responsabilidades, principios **KISS / YAGNI** y tipado fuerte en todo el código:

```text
Cliente HTTP
     │
     ▼
┌──────────────────────────────────────────────────────────┐
│  1. Routers (app/routers/)                               │
│     • Endpoints REST, códigos HTTP semánticos            │
│     • Validación de DTOs con Pydantic v2 (app/schemas/)  │
│     • Traducción de excepciones de dominio a HTTP        │
└──────────────────────────┬───────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────┐
│  2. Services (app/services/)                             │
│     • Reglas de negocio y cálculos deterministas Decimal │
│     • Desglose fiscal ARCA (base_imponible + iva_21)     │
│     • Control transaccional ACID (commit / rollback)     │
└──────────────────────────┬───────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────┐
│  3. Repositories (app/repositories/)                     │
│     • Consultas SQLAlchemy 2.0 parametrizadas (select()) │
│     • Filtros estrictos de soft delete (eliminado_en)    │
│     • Descuento atómico de stock (UPDATE ... RETURNING)  │
└──────────────────────────┬───────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────┐
│  Persistencia: PostgreSQL 15+ (db/) + ORM (app/models/)  │
│     • 3FN con excepción contable en venta_items          │
│     • Maestras con Soft Delete / Transaccionales Append  │
└──────────────────────────────────────────────────────────┘
```

### Stack Oficial Activo
| Componente | Tecnología | Estado |
| :--- | :--- | :--- |
| Lenguaje | Python 3.13 (`>=3.12`) | Configurado en `.venv` |
| Framework Web | FastAPI + Uvicorn | Operativo |
| ORM / Base de Datos | SQLAlchemy 2.0 + `psycopg2-binary` + PostgreSQL | Operativo |
| Validación / Config | Pydantic v2 + `pydantic-settings` + `python-dotenv` | Operativo |
| Testing | `pytest` + `httpx` (`TestClient`) | Operativo (7 tests) |
| Contenedores / CI | Docker + `docker-compose` + GitHub Actions | Pendiente |

---

## 2. Módulos y Porcentaje de Completado

| Módulo | % Completado | Qué está implementado | Qué falta |
| :--- | :---: | :--- | :--- |
| **Base de Datos y SQL (`db/`)** | **100%** | `00_init_db.sql`, `01_schema.sql` (8 tablas + índices + FKs `ON DELETE RESTRICT`), `02_seed.sql` (reset + ~200 ventas en 180 días con fechas relativas a `NOW()`), `03_queries_cuadratura.sql` (4 reportes/auditorías), `04_transacciones_y_staging.sql` (ACID + ETL precios). | Migraciones versionadas (ej. Alembic) si se decide incorporar a futuro. |
| **Core Backend (`app/core/`, `app/main.py`)** | **90%** | `config.py` (`BaseSettings`), `database.py` (engine con `pool_pre_ping`, normalización `postgresql+psycopg2://`, `DeclarativeBase`, `get_db()`), `logging.py` estructurado, `GET /health` con `SELECT 1`. | Agregar `request_id` por petición en logs (middleware). |
| **Productos (`productos`)** | **100%** | Modelo ORM, Schemas (`Create`, `Update` con validación anti-null, `Response`), Repository con filtro `eliminado_en IS NULL`, Service con validación de categoría y SKU único (`409`), Router CRUD completo (`GET`, `POST`, `PATCH`, `DELETE` soft-delete). | Paginación/filtros opcionales en `GET /productos` (bajo demanda). |
| **Ventas (`ventas`, `venta_items`, `movimientos_stock`)** | **85%** | Modelos ORM, Schemas (`Create`/`Response`), `POST /ventas` en transacción ACID con descuento atómico de stock (`WHERE stock_actual >= cantidad RETURNING`), orden anti-deadlock, cálculo exacto de IVA 21% en `Decimal`, `clave_idempotencia`, `GET /ventas/{id}`. | `GET /ventas` (listado/filtros por fecha o cliente) y futura integración CAE/CAEA (ARCA). |
| **Testing Automatizado (`tests/`)** | **65%** | `conftest.py` con aislamiento transaccional real (`create_savepoint` + `rollback`), `pytest.ini`, 7 tests de integración pasando (`health`, `productos`, `ventas` con IVA, idempotencia y rollback). | Tests para módulos pendientes (notas de crédito, recetas, auth/RBAC, bloqueo de borrado de comprobantes). |
| **Categorías (`categorias`)** | **25%** | Tabla SQL + seed + Modelo ORM `Categoria` + validación de categoría activa desde `ProductoService`. | Schemas, Repository, Service y Router CRUD (`/categorias`). |
| **Clientes (`clientes`)** | **25%** | Tabla SQL + seed + Modelo ORM `Cliente` + validación de cliente activo desde `VentaService`. | Schemas, Repository, Service y Router CRUD (`/clientes`). |
| **Notas de Crédito (`notas_credito`)** | **20%** | Tabla SQL append-only + datos seed (totales y parciales) + consulta de Ventas Netas en `03_queries_cuadratura.sql`. | Modelo ORM, Schemas, Repository, Service y endpoints `POST /notas-credito` (anulación fiscal sin borrar ventas). |
| **Recetas y Costeo (`receta_insumos`)** | **20%** | Tabla SQL con `merma_pct` + recetas en seed + query de huérfanos y cálculo de costo teórico real con merma en `03_queries_cuadratura.sql`. | Modelo ORM, Schemas, Service de cálculo de costos y endpoints `/recetas`. |
| **Stock y Staging de Precios** | **30%** | Modelo ORM `MovimientoStock`, salidas automáticas por venta y patrón SQL de staging en `04_transacciones_y_staging.sql`. | Endpoints de entrada/ajuste manual de stock, consulta de kardex y carga de lista de proveedor vía API. |
| **Autenticación y Roles (RBAC)** | **0%** | Definido en estándares (`dueno` vs `empleado`, JWT, `bcrypt`/`argon2`). | Tabla/modelo `usuarios`, hashing, login JWT y dependencias de autorización por rol. |
| **DevOps (Docker + CI)** | **0%** | Definido en estándares (`Dockerfile`, `docker-compose.yml`, GitHub Actions con `pytest`). | Crear `Dockerfile`, `docker-compose.yml` y workflow `.github/workflows/ci.yml`. |

> **Avance global estimado del backend core MVP:** **~55%** (Base de datos completa, arquitectura en 3 capas consolidada, flujo crítico de Productos + Ventas ACID operativo y cubierto por tests de integración).

---

## 3. Entidades del Sistema (BD vs. Backend)

| # | Tabla PostgreSQL | Patrón de Ciclo de Vida | Modelo ORM (`app/models/`) | Schemas (`app/schemas/`) | Endpoints API (`app/routers/`) |
| :-: | :--- | :--- | :---: | :---: | :--- |
| 1 | `categorias` | Maestra (Soft Delete) | `Categoria` ✅ | ⬜ | ⬜ |
| 2 | `clientes` | Maestra (Soft Delete) | `Cliente` ✅ | ⬜ | ⬜ |
| 3 | `productos` | Maestra (Soft Delete) | `Producto` ✅ | `ProductoCreate`, `ProductoUpdate`, `ProductoResponse` ✅ | `GET/POST /productos`, `GET/PATCH/DELETE /productos/{id}` ✅ |
| 4 | `receta_insumos` | Relación N:M con merma | ⬜ | ⬜ | ⬜ |
| 5 | `ventas` | Transaccional (Append-Only) | `Venta` ✅ | `VentaCreate`, `VentaResponse` ✅ | `POST /ventas`, `GET /ventas/{id}` ✅ |
| 6 | `venta_items` | Transaccional (Append-Only, precio congelado) | `VentaItem` ✅ | `VentaItemCreate`, `VentaItemResponse` ✅ | Incluido en `/ventas` ✅ |
| 7 | `movimientos_stock` | Inventario (Append-Only) | `MovimientoStock` ✅ | ⬜ | Generado automáticamente en `POST /ventas` ✅ |
| 8 | `notas_credito` | Fiscal/Contable (Append-Only) | ⬜ | ⬜ | ⬜ |

*(Auxiliar de ETL en SQL: `staging_precios_proveedor` definida en `db/04_transacciones_y_staging.sql`).*

---

## 4. Suite de Tests Implementados (`tests/`)

### Estrategia de Aislamiento
- **`tests/conftest.py`**:
  - `db_session`: Abre una conexión real contra PostgreSQL (`connection.begin()`) y crea una sesión con `join_transaction_mode="create_savepoint"`. Esto permite que los `Service` ejecuten `db.commit()` y `db.rollback()` reales durante el test, y al finalizar `transaction.rollback()` deshace todos los cambios dejando la base limpia.
  - `client`: Usa `TestClient(app)` con `app.dependency_overrides[get_db]`.

### Casos de Prueba Activos (7/7 pasando)

| Archivo | Test | Qué valida |
| :--- | :--- | :--- |
| `tests/test_health.py` | `test_health_check_ok` | `GET /health` devuelve `200 OK`, `status == "ok"` y `database == "connected"` ejecutando `SELECT 1`. |
| `tests/test_productos.py` | `test_listar_productos_activos` | `GET /productos` devuelve `200 OK`, lista no vacía y únicamente productos con `eliminado_en IS NULL`. |
| `tests/test_productos.py` | `test_crear_producto_y_conflicto_sku` | `POST /productos` crea con `201 Created` (validando `Decimal`) y repetir el mismo `sku` devuelve `409 Conflict`. |
| `tests/test_productos.py` | `test_soft_delete_oculta_producto` | `DELETE /productos/{id}` devuelve `204 No Content`, luego `GET /productos/{id}` devuelve `404 Not Found` y no aparece en el listado activo. |
| `tests/test_ventas.py` | `test_crear_venta_exitosa_y_descuento_stock` | `POST /ventas` devuelve `201 Created`, verifica `base_imponible + iva_21 == total` en `Decimal`, precio congelado, descuento exacto de `stock_actual` y lectura vía `GET /ventas/{id}`. |
| `tests/test_ventas.py` | `test_venta_idempotencia_duplicada` | Repetir `clave_idempotencia` devuelve `201` la primera vez y `409 Conflict` la segunda, sin descontar stock dos veces. |
| `tests/test_ventas.py` | `test_venta_stock_insuficiente_hace_rollback` | Venta con 1 ítem válido (ID menor, descontado primero) y 1 ítem con cantidad `99999` devuelve `400 Bad Request` y comprueba que el stock del primer ítem **no cambió** (rollback ACID real). |

**Comando de ejecución:**
```powershell
pytest -v
```

---

## 5. Cumplimiento de Estándares (`ESTANDARES_Y_REGLAS_PROYECTO.md`)

| Área | Regla del Estándar | Cumplimiento | Evidencia |
| :--- | :--- | :---: | :--- |
| **BD** | 3FN + excepción contable (`precio_unitario` congelado en `venta_items`) | ✅ | `db/01_schema.sql`, `app/services/venta_service.py` |
| **BD** | PKs con `INT GENERATED ALWAYS AS IDENTITY` (sin `SERIAL`) | ✅ | `db/01_schema.sql` |
| **BD** | Tipos estrictos (`NUMERIC(12,2)`, `NUMERIC(12,4)`, `TIMESTAMPTZ`, sin `FLOAT`) | ✅ | `db/01_schema.sql`, `app/models/` |
| **BD** | `CHECK (>= 0 / > 0)` y `ON DELETE RESTRICT` (sin `CASCADE` en históricos) | ✅ | `db/01_schema.sql` |
| **BD** | Maestras con `soft_delete` (`eliminado_en`) y Transaccionales `Append-Only` | ✅ | `db/01_schema.sql`, `producto_repository.py`, `venta_repository.py` |
| **Backend** | Arquitectura en 3 capas (`routers` -> `services` -> `repositories`) | ✅ | `app/routers/`, `app/services/`, `app/repositories/` |
| **Backend** | Pydantic v2 con `Decimal` obligatorio y tipado fuerte | ✅ | `app/schemas/producto.py`, `app/schemas/venta.py` |
| **Backend** | Transacciones ACID + descuento atómico (`WHERE stock_actual >= cantidad`) | ✅ | `app/repositories/venta_repository.py`, `app/services/venta_service.py` |
| **Backend** | Clave de idempotencia `UNIQUE` en ventas | ✅ | `ventas.clave_idempotencia`, `VentaService.crear_venta` |
| **Backend** | Verbos REST y códigos HTTP exactos (`200`, `201`, `204`, `400`, `404`, `409`, `422`, `503`) | ✅ | `app/routers/productos.py`, `app/routers/ventas.py`, `app/main.py` |
| **Seguridad** | Secretos en `.env` (ignorado en `.gitignore`) + `.env.example` sin valores reales | ✅ | `.gitignore`, `.env.example`, `app/core/config.py` |
| **Seguridad** | Consultas 100% parametrizadas (Anti SQL Injection CWE-89) | ✅ | SQLAlchemy 2.0 `select()` / `update()` en repositorios |
| **Seguridad** | Errores sanitizados sin exponer *stack traces* ni detalles internos de BD | ✅ | Excepciones de dominio en services + captura en routers y `/health` |
| **Seguridad** | Autenticación JWT + contraseñas hasheadas + RBAC (`dueno` vs `empleado`) | ⬜ | Pendiente de implementación |
| **Observabilidad** | Logs estructurados + `GET /health` | 🟡 | `app/core/logging.py` y `/health` listos; falta `request_id` |
| **Fiscal / Gastro** | Discriminación `base_imponible` + `iva_21` + inmutabilidad fiscal | ✅ | `VentaService`, esquema `ventas` y `notas_credito` |
| **Fiscal / Gastro** | Cálculo de costos con mermas y costo de reposición | 🟡 | Implementado en SQL (`03_queries_cuadratura.sql`); falta exponer en API |
| **DevOps** | `Dockerfile` + `docker-compose.yml` + GitHub Actions CI con `pytest` | ⬜ | Pendiente de implementación |
| **Git** | GitHub Flow con ramas cortas `feat/...` y commits atómicos | ✅ | 7 ramas/commits atómicos limpios |

---

## 6. Historial de Hitos (Git)

1. `55706fe` — Initial commit (`.gitignore`)
2. `85688c8` — `feat(db)`: Esquema inicial de 8 tablas (`01_schema.sql`) y seed (`02_seed.sql`)
3. `5c3ed1f` — `feat(db)`: Queries de auditoría, cuadratura y costeo con merma (`03_queries_cuadratura.sql`)
4. `c9c2eaa` — `feat(db)`: Transacciones ACID de venta y patrón staging de precios (`04_transacciones_y_staging.sql`)
5. `dd1f684` — `feat(api)`: Estructura base FastAPI en 3 capas y `GET /health`
6. `0fac874` — `feat(api)`: CRUD completo de productos con soft delete
7. `94e6561` — `feat(api)`: Endpoints transaccionales `POST /ventas` y `GET /ventas/{id}` con ACID e idempotencia
8. `48deb07` — `test(api)`: Suite de tests de integración con `pytest` y rollback aislado

---

## 7. Próximos Pasos Sugeridos

1. **Notas de Crédito (`POST /notas-credito`):** Completar la inmutabilidad fiscal permitiendo anular total o parcialmente ventas sin borrarlas + tests.
2. **CRUD de Categorías y Clientes:** Exponer endpoints REST para completar las tablas maestras.
3. **Recetas y Costeo en API (`/recetas`):** Llevar la lógica de merma de `03_queries_cuadratura.sql` al backend Python (`Decimal`).
4. **Autenticación JWT y RBAC (`dueno` vs `empleado`):** Proteger endpoints de costos, ajustes de stock y anulaciones.
5. **Docker + GitHub Actions CI:** Crear `Dockerfile`, `docker-compose.yml` y pipeline automático que ejecute `pytest` en cada PR.
