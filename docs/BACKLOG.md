# Backlog Completo de Ingeniería - SistemaDeGestionGastronomico

Este documento contiene el desglose jerárquico de Épicas, Historias de Usuario y Actividades Técnicas detalladas con sus respectivos archivos, rutas, pasos de checklist y criterios de aceptación.

## Épica 1: Infraestructura Core, Base de Datos y Estándares de Calidad
*Descripción:* Implementación del esquema físico en PostgreSQL 15+ (3FN, tipos NUMERIC, TIMESTAMPTZ, índices parciales y restricciones ON DELETE RESTRICT), arquitectura backend en 3 capas con FastAPI y SQLAlchemy 2.0, endpoint GET /health, logging estructurado rotativo, protección OWASP base, suite de integración en pytest con rollback aislado y preparación de Docker y GitHub Actions CI.

### Historia: Esquema físico PostgreSQL 15+ y restricciones de integridad
- **Prioridad:** Alta
- **Estimación:** 5 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero contar con una base de datos relacional en 3FN con tipos NUMERIC, auditoría TIMESTAMPTZ y restricciones ON DELETE RESTRICT para garantizar la integridad financiera e histórica del negocio

#### Actividades Técnicas Desglosadas:
##### 1. Crear script DDL completo en db/01_schema.sql
- **Rol:** DBA / Backend Engineer
- **Componente/Archivo:** `01_schema.sql` en la ruta `db/01_schema.sql`
- **Módulo:** Base de Datos Core
- **Etiquetas:** BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Definir las 15 tablas en PostgreSQL 15+ (maestras con eliminado_en TIMESTAMPTZ, transaccionales Append-Only, configuracion_marca con CHECK id = 1 y staging_precios_proveedor en VARCHAR) usando INT GENERATED ALWAYS AS IDENTITY y NUMERIC(12,2)/NUMERIC(12,4).
  - [ ] Paso 2: Configurar restricciones CHECK (>= 0, > 0, rangos de merma_pct y estados válidos) y claves foráneas con ON DELETE RESTRICT.
  - [ ] Paso 3: Ejecutar psql -f db/01_schema.sql en base local y verificar creación limpia sin errores ni tipos FLOAT.
- **Criterios de Aceptación (BDD):**
  - Given una base de datos PostgreSQL 15+ vacía, When se ejecuta db/01_schema.sql, Then se crean las 15 tablas sin errores usando INT GENERATED ALWAYS AS IDENTITY para todas las PKs.
  - Verificación técnica: Ninguna columna monetaria o de cantidad utiliza FLOAT/DOUBLE; se emplean estrictamente NUMERIC(12,2), NUMERIC(12,4) y TIMESTAMPTZ para auditoría.
  - Given un intento de borrar físicamente una categoría o producto referenciado en ventas, When se ejecuta DELETE, Then PostgreSQL rechaza la operación mediante ON DELETE RESTRICT.

##### 2. Crear índices parciales y script de siembra db/02_seed.sql
- **Rol:** DBA / Backend Engineer
- **Componente/Archivo:** `02_seed.sql` en la ruta `db/02_seed.sql`
- **Módulo:** Base de Datos Core
- **Etiquetas:** BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Agregar índices parciales WHERE eliminado_en IS NULL en productos, insumos, clientes y proveedores, más índices compuestos en ventas, compras, movimientos_stock e historial_precios_insumo.
  - [ ] Paso 2: Implementar db/02_seed.sql dentro de BEGIN ... COMMIT con TRUNCATE ... RESTART IDENTITY CASCADE y fechas relativas a NOW().
  - [ ] Paso 3: Ejecutar el script dos veces consecutivas para validar idempotencia y comprobar integridad referencial.
- **Criterios de Aceptación (BDD):**
  - Given el esquema creado, When se ejecuta db/02_seed.sql dos veces consecutivas, Then el script completa sin errores manteniendo las secuencias IDENTITY reiniciadas desde 1 (idempotencia).
  - Verificación técnica: Existen índices parciales con condición WHERE eliminado_en IS NULL en productos, insumos, clientes y proveedores, además de índices compuestos en ventas y compras.
  - Given los datos sembrados, Then existen casos borde verificables: registros con Soft Delete, recetas Nivel 1 y 2, ventas con precios históricos congelados, notas de crédito y filas sucias en staging.

### Historia: Arquitectura base FastAPI en 3 capas, logging rotativo y endpoint /health
- **Prioridad:** Alta
- **Estimación:** 5 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero que el backend implemente la arquitectura Routers-Services-Repositories, logging estructurado rotativo y GET /health con SELECT 1 para asegurar mantenibilidad y diagnóstico rápido de fallos

#### Actividades Técnicas Desglosadas:
##### 1. Configurar Core (config.py, database.py, logging.py) y middleware request_id
- **Rol:** Backend Engineer
- **Componente/Archivo:** `core_bootstrap` en la ruta `app/core/`
- **Módulo:** Core Backend
- **Etiquetas:** BACKEND
- **Checklist de Implementación:**
  - [ ] Paso 1: Implementar Settings(BaseSettings) en app/core/config.py leyendo DATABASE_URL y CORS_ORIGINS desde .env (con .env.example sin secretos).
  - [ ] Paso 2: Configurar engine SQLAlchemy 2.0 con pool_pre_ping=True, DeclarativeBase y dependencia get_db() en app/core/database.py.
  - [ ] Paso 3: Configurar RotatingFileHandler en app/core/logging.py escribiendo en logs/app.log con niveles, etiquetas de módulo y middleware HTTP que inyecte X-Request-ID en cada petición.
- **Criterios de Aceptación (BDD):**
  - Given un archivo .env válido, When inicia la aplicación FastAPI, Then Settings(BaseSettings) carga DATABASE_URL y CORS_ORIGINS sin exponer secretos en el repositorio (.env en .gitignore).
  - Given cualquier petición HTTP entrante, When pasa por el middleware, Then se genera un X-Request-ID único que se incluye en la respuesta y en cada entrada de logs/app.log vía RotatingFileHandler.
  - Verificación técnica: app/core/database.py utiliza SQLAlchemy 2.0 con pool_pre_ping=True y expone la dependencia get_db() cerrando sesiones en bloque finally.

##### 2. Implementar GET /health, CORS y manejador global de excepciones OWASP
- **Rol:** Backend Engineer
- **Componente/Archivo:** `main.py` en la ruta `app/main.py`
- **Módulo:** Core Backend
- **Etiquetas:** BACKEND, API
- **Checklist de Implementación:**
  - [ ] Paso 1: Exponer GET /health ejecutando SELECT 1 contra PostgreSQL y devolviendo 200 OK o 503 Service Unavailable (MD-CORE-002) sin filtrar detalles internos.
  - [ ] Paso 2: Configurar CORSMiddleware con orígenes permitidos por entorno desde app/core/config.py.
  - [ ] Paso 3: Registrar exception handlers globales que traduzcan excepciones de dominio y ValidationError al formato estandarizado MD-XXXX-NNN sin exponer stack traces.
- **Criterios de Aceptación (BDD):**
  - Given PostgreSQL operativo, When se invoca GET /health, Then responde HTTP 200 con status='ok' y database='connected' tras ejecutar SELECT 1.
  - Given PostgreSQL inaccesible, When se invoca GET /health, Then responde HTTP 503 con código MD-CORE-002 sin exponer credenciales ni stack traces.
  - Given una excepción no controlada o error de validación Pydantic, When el manejador global la intercepta, Then retorna el formato estandarizado MD-XXXX-NNN con mensaje sanitizado OWASP.

### Historia: Suite de pruebas con pytest (rollback aislado), Docker y GitHub Actions CI
- **Prioridad:** Media
- **Estimación:** 5 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero contar con tests de integración aislados con cobertura mínima del 70%, contenedores Docker y pipeline CI para validar automáticamente cada cambio sin romper flujos críticos

#### Actividades Técnicas Desglosadas:
##### 1. Configurar conftest.py con aislamiento transaccional y tests base
- **Rol:** QA / Backend Engineer
- **Componente/Archivo:** `conftest.py` en la ruta `tests/conftest.py`
- **Módulo:** Testing Automatizado
- **Etiquetas:** BACKEND, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Crear fixture db_session usando connection.begin() y Session(join_transaction_mode='create_savepoint') con rollback final tras cada test.
  - [ ] Paso 2: Crear fixture client usando TestClient(app) con app.dependency_overrides[get_db].
  - [ ] Paso 3: Implementar tests/test_health.py y ejecutar pytest -v confirmando que la base de datos queda intacta tras la ejecución.
- **Criterios de Aceptación (BDD):**
  - Given un test de integración que ejecuta db.commit() dentro de un Service, When finaliza el test, Then conftest.py revierte la transacción externa (savepoint + rollback) dejando la BD intacta.
  - Given la ejecución de pytest -v, Then TestClient utiliza app.dependency_overrides[get_db] apuntando a la sesión aislada y tests/test_health.py pasa en verde.
  - Verificación técnica: Ejecutar la suite de tests repetidas veces no acumula registros residuales en PostgreSQL.

##### 2. Crear Dockerfile, docker-compose.yml y workflow .github/workflows/ci.yml
- **Rol:** DevOps / Backend Engineer
- **Componente/Archivo:** `ci_docker_setup` en la ruta `.github/workflows/ci.yml`
- **Módulo:** Infraestructura y CI/CD
- **Etiquetas:** DEVOPS, BACKEND
- **Checklist de Implementación:**
  - [ ] Paso 1: Crear Dockerfile basado en python:3.13-slim instalando dependencias y ejecutando uvicorn app.main:app.
  - [ ] Paso 2: Crear docker-compose.yml levantando servicios api y postgres:15 con volumen persistente y healthcheck.
  - [ ] Paso 3: Configurar .github/workflows/ci.yml con servicio PostgreSQL 15 para correr Ruff y pytest -v automáticamente en cada Pull Request.
- **Criterios de Aceptación (BDD):**
  - Given el comando docker-compose up --build, When finaliza el arranque, Then los contenedores api (Python 3.13) y postgres:15 quedan saludables y GET /health responde 200 OK.
  - Given un Pull Request hacia la rama principal, When se dispara GitHub Actions (.github/workflows/ci.yml), Then levanta PostgreSQL 15, aplica schema/seed, corre Ruff sin errores y ejecuta pytest -v.
  - Verificación técnica: El Dockerfile no copia archivos .env ni .venv dentro de la imagen final.

---

## Épica 2: Gestión de Proveedores, Insumos e Historial de Precios (ETL Staging)
*Descripción:* Desarrollo del CRUD con borrado lógico para proveedores e insumos, registro automático en historial_precios_insumo para trazabilidad cronológica por proveedor y flujo de actualización masiva de costos de reposición mediante la tabla staging_precios_proveedor y operaciones UPSERT por external_id.

### Historia: CRUD de proveedores con borrado lógico
- **Prioridad:** Alta
- **Estimación:** 2 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero crear, listar, editar y desactivar proveedores (nombre, contacto, rubro y notas) para mantener ordenado mi directorio de abastecimiento

#### Actividades Técnicas Desglosadas:
##### 1. Implementar capa completa de Proveedores (Model, Schemas, Repo, Service, Router)
- **Rol:** Backend Engineer
- **Componente/Archivo:** `proveedores` en la ruta `app/routers/proveedores.py`
- **Módulo:** Proveedores
- **Etiquetas:** BACKEND, API, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Crear modelo ORM Proveedor en app/models/proveedor.py y DTOs Pydantic v2 (Create, Update, Response) en app/schemas/proveedor.py.
  - [ ] Paso 2: Implementar ProveedorRepository con filtro eliminado_en IS NULL, ProveedorService y endpoints GET/POST/PATCH/DELETE /proveedores.
  - [ ] Paso 3: Escribir tests de integración en tests/test_proveedores.py validando alta, edición y soft delete.
- **Criterios de Aceptación (BDD):**
  - Given un payload válido en POST /proveedores, When se procesa, Then responde HTTP 201 con el proveedor creado respetando la separación estricta Router -> Service -> Repository.
  - Given un proveedor existente, When se invoca DELETE /proveedores/{id}, Then responde HTTP 204 aplicando Soft Delete (eliminado_en IS NOT NULL) y deja de aparecer en GET /proveedores.
  - Given un ID inexistente o desactivado en GET/PATCH /proveedores/{id}, Then responde HTTP 404 con código MD-CORE-004.

### Historia: Gestión de insumos, costo de reposición e historial cronológico por proveedor
- **Prioridad:** Alta
- **Estimación:** 5 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero registrar y actualizar insumos con su costo de reposición vigente guardando automáticamente el historial en historial_precios_insumo para comparar variaciones de precios entre proveedores

#### Actividades Técnicas Desglosadas:
##### 1. Implementar CRUD de Insumos y registro automático en historial_precios_insumo
- **Rol:** Backend Engineer
- **Componente/Archivo:** `insumos` en la ruta `app/services/insumo_service.py`
- **Módulo:** Insumos y Costos
- **Etiquetas:** BACKEND, API, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Crear modelos ORM Insumo e HistorialPrecioInsumo y schemas con Decimal estricto (costo_reposicion >= 0 -> MD-INSU-003).
  - [ ] Paso 2: En InsumoService, al crear un insumo o modificar su costo_reposicion, insertar automáticamente un registro inmutable en historial_precios_insumo dentro de la misma transacción ACID.
  - [ ] Paso 3: Bloquear soft delete si el insumo está vinculado a recetas activas (409 MD-INSU-005) y cubrir con tests/test_insumos.py.
- **Criterios de Aceptación (BDD):**
  - Given un nuevo insumo o una actualización de costo_reposicion vía PATCH /insumos/{id}, When se guarda en transacción ACID, Then se inserta automáticamente un registro inmutable en historial_precios_insumo.
  - Given un costo_reposicion negativo en el payload, When se envía a la API, Then Pydantic v2 rechaza la petición con HTTP 422 (MD-INSU-003) usando estrictamente Decimal.
  - Given un insumo vinculado a una receta activa, When se intenta desactivar vía DELETE /insumos/{id}, Then responde HTTP 409 Conflict (MD-INSU-005).

##### 2. Exponer endpoint de historial cronológico de precios por insumo y proveedor
- **Rol:** Backend Engineer
- **Componente/Archivo:** `historial_precios_router` en la ruta `app/routers/insumos.py`
- **Módulo:** Insumos y Costos
- **Etiquetas:** BACKEND, API
- **Checklist de Implementación:**
  - [ ] Paso 1: Agregar consultas parametrizadas en InsumoRepository ordenadas por registrado_en DESC con JOIN opcional a proveedores y compras.
  - [ ] Paso 2: Exponer GET /insumos/{id}/historial-precios y GET /proveedores/{id}/historial-precios devolviendo lista tipada con Decimal.
  - [ ] Paso 3: Validar con pytest el orden cronológico descendente y respuesta 404 (MD-CORE-004) para IDs inexistentes.
- **Criterios de Aceptación (BDD):**
  - Given un insumo con múltiples cambios de precio, When se consulta GET /insumos/{id}/historial-precios, Then devuelve los registros ordenados por registrado_en DESC con importes exactos en Decimal.
  - Given un proveedor activo, When se consulta GET /proveedores/{id}/historial-precios, Then lista únicamente el historial asociado a ese proveedor ordenado cronológicamente.
  - Given un ID de insumo o proveedor inexistente, When se consulta el historial, Then responde HTTP 404 (MD-CORE-004).

### Historia: Actualización masiva de precios de insumos mediante Staging y UPSERT
- **Prioridad:** Media
- **Estimación:** 5 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero importar listas de precios de proveedores a la tabla staging_precios_proveedor, validar errores y aplicar UPSERT por external_id para actualizar múltiples costos sin duplicar registros

#### Actividades Técnicas Desglosadas:
##### 1. Implementar carga a staging_precios_proveedor y validación de lote
- **Rol:** Backend Engineer
- **Componente/Archivo:** `staging_service` en la ruta `app/services/staging_service.py`
- **Módulo:** ETL Staging
- **Etiquetas:** BACKEND, API, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Crear modelo StagingPrecioProveedor y endpoint POST /insumos/staging para ingestar filas crudas en VARCHAR.
  - [ ] Paso 2: Implementar validador que aplique TRIM a external_id_raw/nombre_raw y verifique parseo seguro a Decimal de precio_raw.
  - [ ] Paso 3: Retornar resumen de filas válidas y observadas (400 MD-INSU-004 si se intenta procesar un lote con errores sin corregir).
- **Criterios de Aceptación (BDD):**
  - Given una lista cruda con espacios extra y un precio no numérico enviada a POST /insumos/staging, When se ingesta, Then guarda las filas en VARCHAR y devuelve el detalle de filas válidas y observadas.
  - Given filas con precio_raw inválido en staging_precios_proveedor, When se intenta validar/procesar el lote, Then el servicio alerta con HTTP 400 (MD-INSU-004) sin modificar la tabla insumos.
  - Verificación técnica: Los campos external_id_raw y nombre_raw se normalizan con TRIM antes de la validación.

##### 2. Implementar proceso transaccional UPSERT por external_id y actualización de historial
- **Rol:** Backend Engineer
- **Componente/Archivo:** `staging_upsert` en la ruta `app/repositories/staging_repository.py`
- **Módulo:** ETL Staging
- **Etiquetas:** BACKEND, API, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Implementar POST /insumos/staging/procesar ejecutando INSERT ... ON CONFLICT (external_id) DO UPDATE en PostgreSQL dentro de una transacción ACID.
  - [ ] Paso 2: Insertar automáticamente cada variación aplicada en historial_precios_insumo y limpiar las filas procesadas de staging_precios_proveedor.
  - [ ] Paso 3: Validar con pytest la idempotencia del UPSERT (ejecutar dos veces el mismo lote no duplica insumos).
- **Criterios de Aceptación (BDD):**
  - Given un lote válido en staging_precios_proveedor con external_id existentes y nuevos, When se ejecuta POST /insumos/staging/procesar, Then actualiza los existentes e inserta los nuevos en una única transacción ACID.
  - Given el mismo lote procesado dos veces, When se re-ejecuta el UPSERT, Then no se duplican insumos y la operación resulta idempotente.
  - Given una actualización exitosa de costo vía staging, Then se registra la variación en historial_precios_insumo y se limpia el lote procesado de la tabla staging.

---

## Épica 3: Catálogo de Productos, Categorías y Recetas Progresivas (Batch Costing)
*Descripción:* Gestión de categorías y productos con carga rápida en un solo flujo, indicador opcional controla_stock, constructor de recetas progresivo en receta_insumos (Nivel 1 solo insumos sin cantidades y Nivel 2 con cantidad_tanda, merma_pct y rinde_unidades) y recálculo automático de costos vigentes y márgenes ante cambios en precios de insumos.

### Historia: CRUD flexible de categorías y productos con control de stock opcional
- **Prioridad:** Alta
- **Estimación:** 3 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero crear, editar y desactivar categorías y productos definiendo precio de venta, costo manual opcional y el indicador controla_stock para operar sin bloqueos de inventario cuando no lleve stock estricto

#### Actividades Técnicas Desglosadas:
##### 1. Implementar CRUD completo de Categorías con validación ON DELETE RESTRICT
- **Rol:** Backend Engineer
- **Componente/Archivo:** `categorias` en la ruta `app/routers/categorias.py`
- **Módulo:** Catálogo y Productos
- **Etiquetas:** BACKEND, API, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Crear DTOs en app/schemas/categoria.py, CategoriaRepository (eliminado_en IS NULL), CategoriaService y router /categorias.
  - [ ] Paso 2: Validar unicidad de nombre (409 MD-PROD-003) y bloquear DELETE (soft delete) si existen productos activos asociados (409 MD-PROD-004).
  - [ ] Paso 3: Cubrir CRUD y bloqueo de baja con tests/test_categorias.py.
- **Criterios de Aceptación (BDD):**
  - Given un nombre de categoría ya existente, When se envía POST /categorias, Then responde HTTP 409 Conflict con código MD-PROD-003.
  - Given una categoría con productos activos asociados, When se invoca DELETE /categorias/{id}, Then rechaza la operación con HTTP 409 Conflict (MD-PROD-004).
  - Given una categoría sin productos activos, When se invoca DELETE /categorias/{id}, Then aplica Soft Delete (HTTP 204) y la excluye de GET /categorias.

##### 2. Actualizar módulo Productos con costo_unitario_manual, rinde_unidades y controla_stock
- **Rol:** Backend Engineer
- **Componente/Archivo:** `productos` en la ruta `app/services/producto_service.py`
- **Módulo:** Catálogo y Productos
- **Etiquetas:** BACKEND, API, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Actualizar app/models/producto.py y app/schemas/producto.py incorporando costo_unitario_manual (Optional[Decimal]), rinde_unidades (Optional[Decimal]) y controla_stock (bool = False).
  - [ ] Paso 2: Mantener validación de SKU único (409 MD-PROD-001), categoría activa (404 MD-PROD-002) y soft delete.
  - [ ] Paso 3: Actualizar tests/test_productos.py verificando alta rápida sin receta y comportamiento de controla_stock.
- **Criterios de Aceptación (BDD):**
  - Given un alta rápida en POST /productos sin receta ni rinde_unidades, When se envía con precio_venta y costo_unitario_manual opcional, Then crea el producto con HTTP 201 y controla_stock=False por defecto.
  - Given un SKU duplicado o una categoría inactiva, When se intenta crear o editar un producto, Then responde HTTP 409 (MD-PROD-001) o HTTP 404 (MD-PROD-002) respectivamente.
  - Verificación técnica: Todos los campos monetarios y de rendimiento en ProductoCreate/Update/Response están tipados como Decimal.

### Historia: Armado progresivo de recetas gastronómicas (Nivel 1 y Nivel 2)
- **Prioridad:** Alta
- **Estimación:** 5 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero vincular insumos a un producto sin exigir cantidades inicialmente (Nivel 1) y poder editar luego cantidad_tanda, merma_pct y rinde_unidades (Nivel 2) para estructurar mis recetas gradualmente

#### Actividades Técnicas Desglosadas:
##### 1. Implementar modelo RecetaInsumo y endpoints progresivos /productos/{id}/receta
- **Rol:** Backend Engineer
- **Componente/Archivo:** `recetas` en la ruta `app/routers/recetas.py`
- **Módulo:** Recetas Progresivas
- **Etiquetas:** BACKEND, API, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Crear modelo ORM RecetaInsumo y DTOs permitiendo cantidad_tanda=None (Nivel 1) y validando 0 <= merma_pct < 100 (422 MD-PROD-006).
  - [ ] Paso 2: Exponer GET/POST/PATCH/DELETE en /productos/{id}/receta controlando duplicados de insumo (409 MD-PROD-005).
  - [ ] Paso 3: Probar con pytest la transición progresiva de Nivel 1 (sin cantidades) a Nivel 2 (con cantidades y merma).
- **Criterios de Aceptación (BDD):**
  - Given un producto activo, When se vincula un insumo en POST /productos/{id}/receta con cantidad_tanda=None (Nivel 1), Then se guarda exitosamente permitiendo completar cantidades más adelante.
  - Given un insumo ya vinculado en Nivel 1, When se envía PATCH /productos/{id}/receta/{insumo_id} con cantidad_tanda > 0 y merma_pct válida, Then actualiza la receta a Nivel 2.
  - Given un intento de agregar un insumo duplicado o una merma_pct >= 100 o < 0, Then responde HTTP 409 (MD-PROD-005) o HTTP 422 (MD-PROD-006).

### Historia: Recálculo automático de costos unitarios y márgenes ante cambios de insumos
- **Prioridad:** Alta
- **Estimación:** 5 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero que al modificar el costo de reposición de un insumo se recalculen automáticamente los costos y márgenes de los productos con receta Nivel 2 para ajustar mis precios a tiempo y no perder plata

#### Actividades Técnicas Desglosadas:
##### 1. Implementar motor determinista de Batch Costing en CosteoService (Decimal)
- **Rol:** Backend Engineer
- **Componente/Archivo:** `costeo_service.py` en la ruta `app/services/costeo_service.py`
- **Módulo:** Recetas Progresivas
- **Etiquetas:** BACKEND
- **Checklist de Implementación:**
  - [ ] Paso 1: Programar cálculo exacto en Decimal: costo_insumo_ajustado = (cantidad_tanda / (Decimal('1') - merma_pct / Decimal('100'))) * costo_reposicion.
  - [ ] Paso 2: Dividir la suma de insumos por producto.rinde_unidades con redondeo ROUND_HALF_UP a 2 decimales; aplicar fallback a costo_unitario_manual si faltan cantidades o rinde.
  - [ ] Paso 3: Exponer el costo vigente y margen porcentual calculado en ProductoResponse.
- **Criterios de Aceptación (BDD):**
  - Given un producto con receta Nivel 2 y rinde_unidades > 0, When CosteoService calcula el costo, Then aplica exactamente (cantidad_tanda / (1 - merma_pct/100)) * costo_reposicion dividido por rinde_unidades con Decimal y ROUND_HALF_UP.
  - Given un producto en Nivel 1 (sin cantidades) o sin rinde_unidades, When CosteoService resuelve el costo, Then retorna costo_unitario_manual como fallback sin lanzar error de división por cero.
  - Verificación técnica: ProductoResponse incluye costo_vigente y margen_pct calculados de forma determinista.

##### 2. Exponer previsualización de impacto en márgenes y tests de precisión
- **Rol:** Backend Engineer
- **Componente/Archivo:** `test_costeo.py` en la ruta `tests/test_costeo.py`
- **Módulo:** Recetas Progresivas
- **Etiquetas:** BACKEND, API
- **Checklist de Implementación:**
  - [ ] Paso 1: Implementar GET /insumos/{id}/productos-afectados?nuevo_costo=X devolviendo costo actual, costo proyectado y margen proyectado por producto.
  - [ ] Paso 2: Escribir tests unitarios y de integración en tests/test_costeo.py cubriendo 100% de la matemática en Decimal (mermas, rinde, fallback manual y sin división por cero).
  - [ ] Paso 3: Verificar que ningún cálculo utilice float.
- **Criterios de Aceptación (BDD):**
  - Given un insumo utilizado en recetas Nivel 2, When se invoca GET /insumos/{id}/productos-afectados?nuevo_costo=X, Then devuelve por cada producto su costo actual, costo proyectado y margen proyectado sin persistir cambios.
  - Given la ejecución de tests/test_costeo.py, Then se verifica el 100% de cobertura en fórmulas de merma, rinde, fallback manual y ausencia total de tipos float.
  - Verificación técnica: Los resultados proyectados coinciden al centavo con el cálculo manual en Decimal.

---

## Épica 4: Cuaderno Digital de Pedidos, Ventas ACID y Clientes
*Descripción:* Directorio de clientes frecuentes y registro rápido de pedidos (WhatsApp, Messenger o mostrador) con soporte para clientes ocasionales, seguimiento independiente de estado_pedido y estado_pago (señas y medios de pago), congelamiento histórico de precio_unitario y costo_unitario en venta_items, comprobante TICKET_X preparado para ARCA, idempotencia por clave_idempotencia (HTTP 409), movimientos_stock y anulaciones inmutables mediante notas_credito.

### Historia: Directorio básico de clientes con búsqueda rápida y borrado lógico
- **Prioridad:** Alta
- **Estimación:** 2 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero crear, buscar, editar y desactivar clientes frecuentes con su WhatsApp y notas para agilizar la toma de pedidos y el seguimiento de saldos

#### Actividades Técnicas Desglosadas:
##### 1. Implementar capa completa de Clientes con búsqueda por nombre y WhatsApp
- **Rol:** Backend Engineer
- **Componente/Archivo:** `clientes` en la ruta `app/routers/clientes.py`
- **Módulo:** Clientes
- **Etiquetas:** BACKEND, API, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Crear DTOs Pydantic v2 en app/schemas/cliente.py y ClienteRepository con filtro eliminado_en IS NULL y búsqueda ILIKE parametrizada por nombre o whatsapp.
  - [ ] Paso 2: Implementar ClienteService y endpoints GET/POST/PATCH/DELETE /clientes.
  - [ ] Paso 3: Validar búsqueda, paginación y soft delete en tests/test_clientes.py.
- **Criterios de Aceptación (BDD):**
  - Given clientes cargados, When se consulta GET /clientes?q=texto, Then filtra por nombre o whatsapp usando ILIKE parametrizado excluyendo registros con eliminado_en IS NOT NULL.
  - Given un cliente activo, When se ejecuta DELETE /clientes/{id}, Then responde HTTP 204 aplicando Soft Delete sin afectar ventas históricas asociadas.
  - Verificación técnica: tests/test_clientes.py valida creación, búsqueda parcial, edición y baja lógica.

### Historia: Registro de pedidos ACID con congelamiento histórico, TICKET_X e idempotencia
- **Prioridad:** Alta
- **Estimación:** 8 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero registrar pedidos de clientes frecuentes u ocasionales con clave_idempotencia única, congelando precio_unitario y costo_unitario en venta_items y emitiendo TICKET_X (iva = 0) para resguardar la rentabilidad histórica y evitar duplicados

#### Actividades Técnicas Desglosadas:
##### 1. Actualizar VentaService para congelar costo_unitario, soportar TICKET_X y controla_stock
- **Rol:** Backend Engineer
- **Componente/Archivo:** `venta_service.py` en la ruta `app/services/venta_service.py`
- **Módulo:** Pedidos y Ventas
- **Etiquetas:** BACKEND, API, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Modificar POST /ventas para obtener el costo vigente desde CosteoService y congelar precio_unitario y costo_unitario en venta_items.
  - [ ] Paso 2: Configurar tipo_comprobante='TICKET_X', base_imponible=total e iva_21=Decimal('0.00') por defecto, manteniendo compatibilidad con desglose de IVA para ARCA.
  - [ ] Paso 3: Ejecutar descuento atómico de stock (WHERE stock_actual >= cantidad) y registro en movimientos_stock únicamente cuando producto.controla_stock sea True.
- **Criterios de Aceptación (BDD):**
  - Given una venta creada vía POST /ventas, When se persiste en venta_items, Then congela tanto precio_unitario como costo_unitario vigente obtenido desde CosteoService.
  - Given una venta sin especificar tipo de comprobante, Then se registra con tipo_comprobante='TICKET_X', base_imponible=total e iva_21=Decimal('0.00').
  - Given un producto con controla_stock=False, When se vende con stock_actual=0, Then la venta se aprueba sin bloquear; si controla_stock=True, ejecuta descuento atómico y registra SALIDA en movimientos_stock.

##### 2. Validar cliente ocasional, idempotencia (409) y suite de tests ACID
- **Rol:** QA / Backend Engineer
- **Componente/Archivo:** `test_ventas.py` en la ruta `tests/test_ventas.py`
- **Módulo:** Pedidos y Ventas
- **Etiquetas:** BACKEND, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Permitir cliente_id opcional o cliente_ocasional_nombre en VentaCreate y validar clave_idempotencia UNIQUE devolviendo 409 Conflict (MD-VENT-001).
  - [ ] Paso 2: Escribir test que cree una venta, suba el precio del insumo/producto y verifique que venta_items.precio_unitario y costo_unitario permanecen inmutables.
  - [ ] Paso 3: Verificar rollback ACID completo cuando un ítem con controla_stock=TRUE tiene stock insuficiente (400 MD-VENT-003).
- **Criterios de Aceptación (BDD):**
  - Given una venta con cliente_id=None y cliente_ocasional_nombre informado, When se envía POST /ventas, Then se registra correctamente con HTTP 201.
  - Given una segunda petición POST /ventas con la misma clave_idempotencia, When se procesa, Then responde HTTP 409 Conflict (MD-VENT-001) sin duplicar venta ni descontar stock.
  - Given una venta donde el segundo ítem falla por stock insuficiente (controla_stock=True), When ocurre el error 400 (MD-VENT-003), Then el rollback ACID revierte el descuento del primer ítem y la venta; además, subir luego el precio del insumo no altera venta_items históricos.

### Historia: Seguimiento independiente de estado de pedido, señas y medios de pago
- **Prioridad:** Alta
- **Estimación:** 3 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero actualizar de forma independiente el estado del pedido (Pendiente, Entregado, Cancelado) y el estado del pago (Pendiente, Seña, Pagado) junto al medio de pago para reemplazar el cuaderno manual

#### Actividades Técnicas Desglosadas:
##### 1. Implementar PATCH /ventas/{id}/estado y listado filtrado GET /ventas
- **Rol:** Backend Engineer
- **Componente/Archivo:** `ventas_router` en la ruta `app/routers/ventas.py`
- **Módulo:** Pedidos y Ventas
- **Etiquetas:** BACKEND, API
- **Checklist de Implementación:**
  - [ ] Paso 1: Crear DTO VentaEstadoUpdate restringido a estado_pedido, estado_pago, medio_pago y monto_sena, validando monto_sena <= total (400 MD-VENT-004) y bloqueando pasar de CANCELADO a ENTREGADO (400 MD-VENT-007).
  - [ ] Paso 2: Implementar GET /ventas con filtros opcionales por fecha_desde, fecha_hasta, estado_pedido, estado_pago y cliente_id ordenados por creado_en DESC.
  - [ ] Paso 3: Validar que no exista endpoint DELETE /ventas (inmutabilidad Append-Only) y cubrir con pytest.
- **Criterios de Aceptación (BDD):**
  - Given una venta existente, When se envía PATCH /ventas/{id}/estado, Then solo permite modificar estado_pedido, estado_pago, medio_pago y monto_sena, manteniendo inmutables total y clave_idempotencia.
  - Given monto_sena > total o un intento de pasar de CANCELADO a ENTREGADO, Then responde HTTP 400 con códigos MD-VENT-004 o MD-VENT-007 respectivamente.
  - Given GET /ventas con filtros por fecha, estado_pedido, estado_pago o cliente_id, Then devuelve el listado ordenado por creado_en DESC y no existe endpoint DELETE /ventas.

### Historia: Anulaciones inmutables mediante notas de crédito y kardex de stock
- **Prioridad:** Media
- **Estimación:** 5 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero registrar anulaciones totales o parciales en notas_credito y movimientos de entrada/ajuste en movimientos_stock sin borrar registros históricos para mantener trazabilidad contable

#### Actividades Técnicas Desglosadas:
##### 1. Implementar módulo Notas de Crédito (Append-Only) y validación de saldo
- **Rol:** Backend Engineer
- **Componente/Archivo:** `notas_credito` en la ruta `app/routers/notas_credito.py`
- **Módulo:** Pedidos y Ventas
- **Etiquetas:** BACKEND, API, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Crear modelo ORM NotaCredito, DTOs Pydantic v2 y NotaCreditoRepository sin método delete.
  - [ ] Paso 2: Implementar POST /notas-credito validando en transacción ACID que SUM(notas_previas) + monto <= ventas.total (400 MD-VENT-006).
  - [ ] Paso 3: Escribir tests/test_notas_credito.py cubriendo anulación parcial, total y rechazo por exceso de saldo.
- **Criterios de Aceptación (BDD):**
  - Given una venta por $10.000, When se emite una nota de crédito por $3.500 vía POST /notas-credito, Then responde HTTP 201 sin alterar ni borrar el registro original de la venta.
  - Given notas previas por $3.500 sobre la misma venta, When se intenta emitir otra por $7.000, Then rechaza la operación con HTTP 400 (MD-VENT-006).
  - Verificación técnica: NotaCreditoRepository no expone métodos de actualización ni borrado (modelo Append-Only).

##### 2. Exponer endpoints de Kardex (movimientos_stock) para entradas y ajustes
- **Rol:** Backend Engineer
- **Componente/Archivo:** `stock_router` en la ruta `app/routers/stock.py`
- **Módulo:** Stock y Kardex
- **Etiquetas:** BACKEND, API, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Implementar GET /productos/{id}/stock-movimientos ordenado por creado_en DESC.
  - [ ] Paso 2: Implementar POST /stock/movimientos para ENTRADA o AJUSTE (cantidad <> 0 -> 422 MD-STCK-001) actualizando productos.stock_actual en transacción ACID y bloqueando saldos negativos (400 MD-STCK-002).
  - [ ] Paso 3: Validar inmutabilidad del kardex y concurrencia con pytest.
- **Criterios de Aceptación (BDD):**
  - Given un producto activo, When se registra una ENTRADA o AJUSTE vía POST /stock/movimientos, Then actualiza productos.stock_actual e inserta el movimiento en una única transacción ACID.
  - Given un ajuste negativo que dejaría stock_actual < 0 o una cantidad igual a 0, Then responde HTTP 400 (MD-STCK-002) o HTTP 422 (MD-STCK-001).
  - Given GET /productos/{id}/stock-movimientos, Then devuelve el historial inmutable ordenado por creado_en DESC.

---

## Épica 5: Registro de Compras y Tablero de Control de Rentabilidad
*Descripción:* Registro simple de egresos por compras de insumos vinculados opcionalmente al historial de precios de proveedores y generación de reportes consolidados por rango de fechas (semanal y mensual) con ventas cobradas, saldos pendientes, costo estimado de mercadería vendida histórico, total de compras, ganancia neta y ranking de productos por margen y volumen.

### Historia: Registro simple de compras de insumos con vínculo opcional a historial de precios
- **Prioridad:** Alta
- **Estimación:** 3 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero cargar compras de insumos (fecha, proveedor, descripción, monto y medio de pago) para contrastar los egresos reales del negocio contra las ventas cobradas

#### Actividades Técnicas Desglosadas:
##### 1. Implementar módulo Compras (Append-Only) con vínculo opcional a precios
- **Rol:** Backend Engineer
- **Componente/Archivo:** `compras` en la ruta `app/routers/compras.py`
- **Módulo:** Compras
- **Etiquetas:** BACKEND, API, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Crear modelo ORM Compra, schemas con Decimal (monto_total > 0 -> MD-CLIC-002) y CompraRepository Append-Only.
  - [ ] Paso 2: Implementar GET /compras (filtrable por rango de fechas y proveedor_id) y POST /compras con opción de actualizar insumos.costo_reposicion e insertar en historial_precios_insumo con compra_id.
  - [ ] Paso 3: Cubrir registro simple y actualización vinculada en tests/test_compras.py.
- **Criterios de Aceptación (BDD):**
  - Given un gasto válido en POST /compras con monto_total > 0 y medio_pago permitido, Then se registra con HTTP 201 sin permitir eliminación posterior.
  - Given una compra que incluye actualización opcional de precio de insumo, When se confirma, Then actualiza insumos.costo_reposicion e inserta el registro vinculado por compra_id en historial_precios_insumo.
  - Given GET /compras con filtros de fecha y proveedor_id, Then devuelve los egresos correspondientes ordenados por fecha DESC.

### Historia: Tablero de números claros con métricas semanales, mensuales y ranking de productos
- **Prioridad:** Alta
- **Estimación:** 5 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero consultar por rango de fechas las ventas cobradas, saldos pendientes, costo histórico de mercadería vendida, compras, ganancia neta estimada y ranking por margen y volumen para tomar decisiones con datos reales

#### Actividades Técnicas Desglosadas:
##### 1. Implementar ReportesService y endpoints GET /reportes/resumen y /reportes/ranking
- **Rol:** Backend Engineer
- **Componente/Archivo:** `reportes_service.py` en la ruta `app/services/reportes_service.py`
- **Módulo:** Tablero de Control
- **Etiquetas:** BACKEND, API, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Construir consultas SQLAlchemy 2.0 separadas por subconsulta/CTE para evitar duplicación por cardinalidad entre ventas, venta_items, notas_credito y compras.
  - [ ] Paso 2: Exponer GET /reportes/resumen?desde=&hasta= devolviendo ventas cobradas netas, saldos pendientes, costo histórico congelado, total de compras y ganancia neta estimada en Decimal.
  - [ ] Paso 3: Exponer GET /reportes/ranking?desde=&hasta= con top productos por volumen y margen, validando cuadratura exacta en tests/test_reportes.py.
- **Criterios de Aceptación (BDD):**
  - Given un rango de fechas en GET /reportes/resumen, Then calcula ventas cobradas netas (descontando notas_credito), saldos pendientes, costo histórico (SUM cantidad * venta_items.costo_unitario), compras y ganancia neta en Decimal.
  - Given múltiples ítems y notas de crédito en una misma venta, When se ejecutan las consultas de reportes, Then las agregaciones separadas (subconsultas/CTE) evitan cualquier duplicación por cardinalidad.
  - Given GET /reportes/ranking, Then devuelve los productos ordenados por margen y volumen exacto en el período solicitado, verificado mediante tests/test_reportes.py.

---

## Épica 6: Configuración de Marca y Mensajería Preestablecida de WhatsApp
*Descripción:* Administración del registro único configuracion_marca (nombre comercial, logo y horarios de apertura/cierre en JSONB) y gestión CRUD de plantillas_whatsapp con variables dinámicas ({cliente}, {detalle}, {total}) para agilizar confirmaciones, avisos de entrega y solicitudes de seña.

### Historia: Gestión de identidad de marca y horarios de atención
- **Prioridad:** Baja
- **Estimación:** 2 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero configurar el nombre del negocio, logo y horarios de apertura y cierre por día en configuracion_marca para centralizar la identidad del emprendimiento

#### Actividades Técnicas Desglosadas:
##### 1. Implementar GET y PATCH /configuracion/marca sobre registro único
- **Rol:** Backend Engineer
- **Componente/Archivo:** `configuracion_marca` en la ruta `app/routers/configuracion.py`
- **Módulo:** Configuración de Marca
- **Etiquetas:** BACKEND, API, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Crear modelo ORM ConfiguracionMarca (id=1) y esquema Pydantic v2 validando la estructura JSONB de horarios (apertura < cierre -> 422 MD-CONF-002).
  - [ ] Paso 2: Exponer GET /configuracion/marca y PATCH /configuracion/marca actualizando siempre la fila única id=1.
  - [ ] Paso 3: Validar lectura y actualización de horarios en tests/test_configuracion.py.
- **Criterios de Aceptación (BDD):**
  - Given la fila única id=1 en configuracion_marca, When se invoca GET /configuracion/marca, Then devuelve nombre_negocio, logo_url y horarios en JSONB.
  - Given una actualización en PATCH /configuracion/marca con hora de apertura posterior a cierre, Then responde HTTP 422 (MD-CONF-002).
  - Verificación técnica: Ninguna operación puede insertar una fila con id != 1.

### Historia: CRUD de plantillas de mensajes preestablecidos de WhatsApp
- **Prioridad:** Media
- **Estimación:** 3 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero crear, editar y utilizar plantillas de WhatsApp con variables dinámicas ({cliente}, {detalle}, {total}) para responder confirmaciones, avisos de entrega y solicitudes de seña en segundos

#### Actividades Técnicas Desglosadas:
##### 1. Implementar CRUD /plantillas-whatsapp y renderizador de variables dinámicas
- **Rol:** Backend Engineer
- **Componente/Archivo:** `plantillas_whatsapp` en la ruta `app/routers/plantillas_whatsapp.py`
- **Módulo:** Configuración de Marca
- **Etiquetas:** BACKEND, API, BD
- **Checklist de Implementación:**
  - [ ] Paso 1: Crear modelo ORM PlantillaWhatsapp (soft delete), schemas y endpoints GET/POST/PATCH/DELETE /plantillas-whatsapp validando nombre único (409 MD-CONF-001).
  - [ ] Paso 2: Implementar servicio auxiliar para interpolar {cliente}, {detalle} y {total} y generar texto listo para copiar o abrir en wa.me.
  - [ ] Paso 3: Validar interpolación y soft delete en tests/test_plantillas_whatsapp.py.
- **Criterios de Aceptación (BDD):**
  - Given un nombre de plantilla duplicado en POST /plantillas-whatsapp, Then responde HTTP 409 Conflict (MD-CONF-001).
  - Given una plantilla con placeholders {cliente}, {detalle} y {total}, When se invoca el renderizador con datos de un pedido, Then reemplaza todas las variables devolviendo el texto listo para copiar o abrir en wa.me.
  - Given DELETE /plantillas-whatsapp/{id}, Then aplica Soft Delete y deja de listarse entre las plantillas activas.

---

## Épica 7: Interfaz Web Operativa (Next.js — Diseño Suizo Mobile-First)
*Descripción:* Construcción del frontend en Next.js, TypeScript y Tailwind CSS desplegable en Vercel bajo sistema de Diseño Suizo en modo oscuro de alto contraste (WCAG AA), priorizando flujos sin retroceso (especialmente en el alta de productos con categoría inline y receta opcional) y operación ágil desde celular y escritorio.

### Historia: Layout base, navegación y sistema de Diseño Suizo en Dark Mode WCAG AA
- **Prioridad:** Alta
- **Estimación:** 5 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero una interfaz web mobile-first en Next.js y Tailwind con fondo oscuro de alto contraste, tipografía clara y un solo color de acento para operar cómodamente desde celular o escritorio

#### Actividades Técnicas Desglosadas:
##### 1. Inicializar proyecto Next.js + TypeScript + Tailwind y tokens de Diseño Suizo
- **Rol:** Frontend Engineer
- **Componente/Archivo:** `layout.tsx` en la ruta `frontend/src/app/layout.tsx`
- **Módulo:** Frontend Core
- **Etiquetas:** FRONTEND
- **Checklist de Implementación:**
  - [ ] Paso 1: Inicializar Next.js (App Router) + TypeScript estricto + Tailwind CSS configurando paleta Dark Mode (fondo gris profundo, texto claro >= 4.5:1 WCAG AA y único color de acento) y grilla tipográfica suiza.
  - [ ] Paso 2: Crear cliente HTTP tipado en frontend/src/lib/api.ts apuntando a NEXT_PUBLIC_API_URL con manejo centralizado de códigos MD-XXXX-NNN.
  - [ ] Paso 3: Implementar navegación responsive mobile-first cubriendo las rutas del SITEMAP (/, /pedidos, /productos, /insumos, /proveedores, /compras, /clientes, /configuracion).
- **Criterios de Aceptación (BDD):**
  - Given la carga de la aplicación en móvil (375px) y escritorio (1280px), Then respeta el Diseño Suizo en Dark Mode con contraste mínimo WCAG AA (4.5:1) y un único color de acento.
  - Given una respuesta de error MD-XXXX-NNN desde FastAPI, When el cliente HTTP (frontend/src/lib/api.ts) la recibe, Then muestra el mensaje amigable al usuario sin exponer detalles técnicos.
  - Verificación técnica: La navegación cubre todas las rutas del SITEMAP y npm run build compila sin errores de TypeScript.

### Historia: Flujo sin retroceso para alta de productos, categorías inline y recetas progresivas
- **Prioridad:** Alta
- **Estimación:** 5 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero crear productos, agregar categorías inline y vincular insumos rápidos desde una misma pantalla sin volver atrás para evitar fricción y cargar el catálogo en pocos clics

#### Actividades Técnicas Desglosadas:
##### 1. Desarrollar pantalla /productos/nuevo con creación inline y receta progresiva
- **Rol:** Frontend Engineer
- **Componente/Archivo:** `NuevoProductoPage` en la ruta `frontend/src/app/productos/nuevo/page.tsx`
- **Módulo:** Frontend Productos
- **Etiquetas:** FRONTEND
- **Checklist de Implementación:**
  - [ ] Paso 1: Implementar formulario unificado en 1 pantalla para cargar SKU, nombre, precio de venta, costo manual opcional y switch controla_stock sin obligar a retroceder.
  - [ ] Paso 2: Integrar creación inline de categoría (POST /categorias) y selector progresivo de insumos (Nivel 1 solo nombres o Nivel 2 con cantidad_tanda, merma_pct y rinde_unidades).
  - [ ] Paso 3: Validar flujo completo desde móvil en máximo 3 interacciones principales y verificar reflejo en /productos.
- **Criterios de Aceptación (BDD):**
  - Given el usuario en /productos/nuevo, When necesita una categoría inexistente, Then puede crearla inline y seleccionarla automáticamente sin salir del formulario ni perder los datos cargados.
  - Given el usuario creando un producto, Then puede guardarlo sin receta (solo costo manual), vincular insumos en Nivel 1 (sin cantidades) o completar Nivel 2 (cantidades, merma y rinde) en el mismo flujo.
  - Verificación técnica: El switch controla_stock inicia desactivado por defecto y el alta rápida se completa en un máximo de 3 interacciones principales.

### Historia: Vistas operativas de Pedidos, Insumos, Proveedores, Compras, Clientes y Tablero
- **Prioridad:** Alta
- **Estimación:** 8 SP
- **Descripción / CA Funcionales:** Como operador de confianza quiero pantallas ágiles para cargar pedidos en máximo 3 pasos, actualizar precios de insumos viendo productos afectados, disparar mensajes de WhatsApp y visualizar el tablero de rentabilidad

#### Actividades Técnicas Desglosadas:
##### 1. Desarrollar Cuaderno Digital (/pedidos) con carga en 3 pasos y acción WhatsApp
- **Rol:** Frontend Engineer
- **Componente/Archivo:** `PedidosPage` en la ruta `frontend/src/app/pedidos/page.tsx`
- **Módulo:** Frontend Pedidos
- **Etiquetas:** FRONTEND
- **Checklist de Implementación:**
  - [ ] Paso 1: Construir /pedidos con filtros rápidos por estado_pedido y estado_pago, cambio de estado en 1 clic y botón de disparo de plantillas WhatsApp interpoladas.
  - [ ] Paso 2: Construir /pedidos/nuevo con selección de cliente registrado u ocasional, ítems, seña/medio de pago y generación automática de clave_idempotencia (crypto.randomUUID()).
  - [ ] Paso 3: Construir /pedidos/[id] mostrando precio/costo congelado y acción de anulación mediante nota de crédito.
- **Criterios de Aceptación (BDD):**
  - Given el usuario en /pedidos/nuevo, When presiona Guardar dos veces rápido, Then se envía la misma clave_idempotencia (UUID) evitando la duplicación del pedido.
  - Given el listado en /pedidos, When el usuario filtra por estado_pedido o estado_pago y pulsa la acción de WhatsApp, Then abre o copia la plantilla interpolada con cliente, detalle y total del pedido.
  - Given la vista /pedidos/[id], Then muestra el precio_unitario y costo_unitario congelados históricamente y permite emitir una nota de crédito para anulación.

##### 2. Desarrollar vistas de Tablero (/), Insumos (/insumos), Proveedores, Compras y Clientes
- **Rol:** Frontend Engineer
- **Componente/Archivo:** `DashboardYModulos` en la ruta `frontend/src/app/page.tsx`
- **Módulo:** Frontend Operativo
- **Etiquetas:** FRONTEND
- **Checklist de Implementación:**
  - [ ] Paso 1: Implementar Tablero Principal (/) con selector semanal/mensual, KPIs de rentabilidad, ranking de productos y accesos rápidos a Nuevo Pedido y Actualizar Precio.
  - [ ] Paso 2: Implementar /insumos (edición rápida de precio con previsualización de productos afectados e importador /insumos/importar) y /proveedores con historial cronológico.
  - [ ] Paso 3: Implementar /compras, /clientes y /configuracion (identidad de marca, horarios, plantillas WhatsApp y estado /health) manteniendo consistencia visual del Diseño Suizo.
- **Criterios de Aceptación (BDD):**
  - Given el Tablero Principal (/), When el usuario alterna entre vista semanal y mensual, Then actualiza los KPIs de rentabilidad, ranking de productos y mantiene visibles los accesos rápidos a Nuevo Pedido y Actualizar Precio.
  - Given la vista /insumos, When el usuario edita el precio de un insumo, Then visualiza la previsualización de productos afectados y su nuevo margen antes de confirmar.
  - Given las vistas /proveedores, /compras, /clientes y /configuracion, Then permiten operar el historial de precios, egresos, directorio, identidad de marca, plantillas WhatsApp y estado /health en móvil y escritorio sin scroll horizontal.

---

