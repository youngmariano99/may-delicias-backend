# 2. Índices Parciales y Script de Siembra Idempotente (Backend)

## Prerequisitos
- PostgreSQL 15+ corriendo localmente y `psql` accesible en terminal.
- Base de datos de prueba vacía creada (`CREATE DATABASE may_delicias_test;`).

## Pasos
1. Aplicar el esquema con índices parciales y compuestos:
   `psql -U postgres -d may_delicias_test -v ON_ERROR_STOP=1 -f db/01_schema.sql`
2. Ejecutar el script de siembra por primera vez:
   `psql -U postgres -d may_delicias_test -v ON_ERROR_STOP=1 -f db/02_seed.sql`
3. Ejecutar el script de siembra por segunda vez consecutiva para comprobar idempotencia:
   `psql -U postgres -d may_delicias_test -v ON_ERROR_STOP=1 -f db/02_seed.sql`
4. Verificar los índices parciales y compuestos creados:
   `psql -U postgres -d may_delicias_test -c "SELECT indexname, tablename, indexdef FROM pg_indexes WHERE schemaname = 'public' AND indexname LIKE 'idx_%' ORDER BY indexname;"`
5. Verificar que las 15 tablas estén pobladas con `MIN(id) = 1` y casos borde (Soft Delete, recetas Nivel 1 y 2, ventas con precio/costo histórico congelado, notas de crédito y filas sucias en staging).

## Resultado esperado
- Mensaje visible: Ambas ejecuciones de `db/02_seed.sql` finalizan con `COMMIT` sin errores; las 15 tablas quedan pobladas con sus secuencias reiniciadas desde `1`, los 4 índices parciales (`WHERE eliminado_en IS NULL`) y 7 índices compuestos/FK existen en `pg_indexes`, y todos los casos borde están presentes.
- Dónde verificar: Salida de `psql`, tabla `pg_indexes` y consultas `SELECT` sobre las 15 tablas en `may_delicias_test`.
- Código HTTP esperado: N/A (scripts SQL ejecutados directamente en PostgreSQL).
