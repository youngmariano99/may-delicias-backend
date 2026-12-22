# Índice de Pruebas Manuales — May Delicias

| # | Nombre | Tag | Ticket / Actividad | Archivo |
| :-: | :--- | :---: | :--- | :--- |
| 1 | Esquema Físico PostgreSQL 15+ (DDL 15 tablas) | Backend | Crear script DDL completo en db/01_schema.sql | [1_Esquema_Fisico_DDL_Backend.md](1_Esquema_Fisico_DDL_Backend.md) |
| 2 | Índices Parciales y Script de Siembra Idempotente | Backend | Crear índices parciales y script de siembra db/02_seed.sql | [2_Indices_Parciales_y_Seed_Backend.md](2_Indices_Parciales_y_Seed_Backend.md) |
| 3 | Core Backend: Config, BD, Logging Rotativo y X-Request-ID | Backend | Configurar Core (config.py, database.py, logging.py) y middleware request_id | [3_Core_Config_Logging_RequestID_Backend.md](3_Core_Config_Logging_RequestID_Backend.md) |
| 4 | Endpoint GET /health, CORS y Manejador Global de Excepciones OWASP | Backend | Implementar GET /health, CORS y manejador global de excepciones OWASP | [4_Health_CORS_Excepciones_OWASP_Backend.md](4_Health_CORS_Excepciones_OWASP_Backend.md) |
| 5 | Aislamiento Transaccional con Pytest y Tests Base | Backend | Configurar conftest.py con aislamiento transaccional y tests base | [5_Conftest_Aislamiento_Transaccional_Backend.md](5_Conftest_Aislamiento_Transaccional_Backend.md) |
| 6 | Contenedorización Docker, Docker Compose y Pipeline CI | Backend | Crear Dockerfile, docker-compose.yml y workflow .github/workflows/ci.yml | [6_Docker_y_CI_GitHub_Actions_Backend.md](6_Docker_y_CI_GitHub_Actions_Backend.md) |
| 7 | CRUD Completo de Proveedores con Soft Delete | Backend | Implementar capa completa de Proveedores (Model, Schemas, Repo, Service, Router) | [7_CRUD_Proveedores_Backend.md](7_CRUD_Proveedores_Backend.md) |
| 8 | CRUD Completo de Categorías con Validación ON DELETE RESTRICT | Backend | Implementar CRUD completo de Categorías con validación ON DELETE RESTRICT | [8_CRUD_Categorias_Backend.md](8_CRUD_Categorias_Backend.md) |
| 9 | Módulo Productos con Costo Manual, Rinde y Control de Stock Opcional | Backend | Actualizar módulo Productos con costo_unitario_manual, rinde_unidades y controla_stock | [9_CRUD_Productos_Control_Stock_Backend.md](9_CRUD_Productos_Control_Stock_Backend.md) |
| 10 | CRUD de Insumos y Registro Automático en Historial de Precios | Backend | Implementar CRUD de Insumos y registro automático en historial_precios_insumo | [10_CRUD_Insumos_y_Historial_Precios_Backend.md](10_CRUD_Insumos_y_Historial_Precios_Backend.md) |
| 11 | Historial Cronológico de Precios por Insumo y Proveedor | Backend | Exponer endpoint de historial cronológico de precios por insumo y proveedor | [11_Historial_Precios_Insumo_Proveedor_Backend.md](11_Historial_Precios_Insumo_Proveedor_Backend.md) |
| 12 | Carga a Staging de Precios de Proveedor y Validación de Lote | Backend | Implementar carga a staging_precios_proveedor y validación de lote | [12_Carga_Staging_y_Validacion_Lote_Backend.md](12_Carga_Staging_y_Validacion_Lote_Backend.md) |
| 13 | Proceso Transaccional UPSERT de Staging y Actualización de Historial | Backend | Implementar proceso transaccional UPSERT por external_id y actualización de historial | [13_UPSERT_Staging_y_Historial_Precios_Backend.md](13_UPSERT_Staging_y_Historial_Precios_Backend.md) |
| 14 | Recetas Progresivas Nivel 1 y Nivel 2 | Backend | Implementar modelo RecetaInsumo y endpoints progresivos /productos/{id}/receta | [14_Recetas_Progresivas_Nivel1_Nivel2_Backend.md](14_Recetas_Progresivas_Nivel1_Nivel2_Backend.md) |
| 15 | Motor Determinista de Batch Costing en CosteoService | Backend | Implementar motor determinista de Batch Costing en CosteoService (Decimal) | [15_Motor_Batch_Costing_CosteoService_Backend.md](15_Motor_Batch_Costing_CosteoService_Backend.md) |
| 16 | Previsualización de Impacto en Márgenes y Tests de Precisión Decimal | Backend | Exponer previsualización de impacto en márgenes y tests de precisión | [16_Previsualizacion_Impacto_Margenes_Costeo_Backend.md](16_Previsualizacion_Impacto_Margenes_Costeo_Backend.md) |
