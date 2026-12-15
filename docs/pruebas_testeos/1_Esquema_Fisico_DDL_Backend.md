# 1. Esquema Físico PostgreSQL 15+ (Backend)

## Prerequisitos
- PostgreSQL 15+ corriendo localmente y `psql` accesible en terminal.
- Una base de datos vacía de prueba (ej. `may_delicias_test`) creada previamente con `CREATE DATABASE may_delicias_test;`.

## Pasos
1. Ejecutar el script DDL sobre la base de datos vacía:
   `psql -U postgres -d may_delicias_test -v ON_ERROR_STOP=1 -f db/01_schema.sql`
2. Verificar la cantidad de tablas creadas:
   `psql -U postgres -d may_delicias_test -c "\dt"`
3. Verificar que no existan columnas de tipo `real` o `double precision` (`FLOAT`):
   `psql -U postgres -d may_delicias_test -c "SELECT table_name, column_name, data_type FROM information_schema.columns WHERE table_schema = 'public' AND data_type IN ('real', 'double precision');"`
4. Verificar `ON DELETE RESTRICT` intentando borrar una categoría con un producto asociado o un producto referenciado en `venta_items`:
   - Insertar una categoría, un producto, una venta y un `venta_items`.
   - Ejecutar `DELETE FROM productos WHERE id = 1;` y `DELETE FROM categorias WHERE id = 1;`.

## Resultado esperado
- Mensaje visible: `CREATE TABLE` (15 veces) y `COMMIT` sin errores; al intentar `DELETE` sobre registros referenciados, PostgreSQL devuelve `ERROR: update or delete on table ... violates foreign key constraint ...`.
- Dónde verificar: Salida de `psql` / esquema `public` de `may_delicias_test` (15 tablas listadas, 0 filas en la consulta de tipos `FLOAT`, todas las FKs con `delete_rule = 'RESTRICT'`).
- Código HTTP esperado: N/A (script DDL ejecutado directamente en PostgreSQL).
