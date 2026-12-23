# 29. Cuaderno Digital de Pedidos, Carga en 3 Pasos, WhatsApp y Notas de Crédito (Frontend)

## Prerequisitos
- Backend FastAPI activo en `http://localhost:8000` (`.venv` activado: `uvicorn app.main:app --reload`) y PostgreSQL sembrado con `db/02_seed.sql` (aporta 30 ventas con todos los estados, clientes frecuentes, productos y 3 plantillas activas de WhatsApp).
- Archivo `frontend/.env.local` configurado con `NEXT_PUBLIC_API_URL=http://localhost:8000`.
- Servidor frontend corriendo (`cd frontend` y `npm run dev`) en `http://localhost:3000`.

## Pasos
1. **Cuaderno Digital y filtros (`/pedidos`):**
   - Abrir `http://localhost:3000/pedidos` (probar tanto en `375px` como en `1280px`).
   - Combinar los filtros **Estado pedido** (`Pendiente`) y **Estado pago** (`Seña` o `Pendiente`) y comprobar que la lista se actualiza en vivo contra `GET /ventas`.
   - Sobre un pedido `PENDIENTE`, pulsar **Entregar** o **Pagado** (1 clic) y confirmar la actualización inmediata sin recargar la página (`PATCH /ventas/{id}/estado`).
2. **Disparo de plantillas WhatsApp interpoladas:**
   - En cualquier pedido del listado, pulsar **WhatsApp** (o **WA** en escritorio).
   - Cambiar entre las plantillas disponibles (`Confirmación`, `Listo`, `Seña`) y verificar que `{cliente}`, `{detalle}` y `{total}` se reemplazan con los datos reales del pedido (`POST /plantillas-whatsapp/{id}/renderizar`).
   - Probar **Copiar texto** (muestra estado `Copiado`) y el enlace **Abrir WhatsApp** (`wa.me`).
3. **Carga rápida en 3 pasos e idempotencia (`/pedidos/nuevo`):**
   - Pulsar **Nuevo Pedido** (`/pedidos/nuevo`).
   - **Paso 1:** Seleccionar cliente registrado o cliente ocasional (ej. `Camila Gómez`), canal `WHATSAPP` y avanzar.
   - **Paso 2:** Agregar 2 productos con sus cantidades, verificar el total `TICKET_X (IVA $0,00)` y avanzar.
   - **Paso 3:** Seleccionar estado de pago `SENA`, medio `MERCADO_PAGO`, monto de seña menor al total, observar el UUID en **Idempotencia (UUID)** y hacer **doble clic rápido** en **Guardar Pedido**.
   - Comprobar en DevTools (pestaña Network) y en `/pedidos` que solo se creó **un único pedido** (la clave `clave_idempotencia` bloquea cualquier duplicación).
4. **Detalle congelado y emisión de nota de crédito (`/pedidos/[id]`):**
   - Abrir el detalle del pedido recién creado (`/pedidos/[id]`).
   - Verificar la tabla **Ítems con Precio y Costo Congelados** mostrando `Precio unit.` y `Costo unit.` congelados al confirmar la venta.
   - En **Notas de Crédito y Anulaciones**, emitir una anulación parcial (o pulsar **Total**) ingresando un motivo y pulsar **Emitir Nota de Crédito** (`POST /notas-credito`).
   - Intentar emitir una segunda nota de crédito que supere el **Saldo disponible** y verificar el banner inline `MD-VENT-006` (sin `alert()` nativo).

## Resultado esperado
- Mensaje visible: `Pedido #<id> registrado correctamente.` tras guardar en `/pedidos/nuevo`, texto interpolado en el modal de WhatsApp y nueva `NC #<id>` descontada del **Neto vigente** en `/pedidos/[id]`.
- Dónde verificar: `http://localhost:3000/pedidos`, `http://localhost:3000/pedidos/nuevo` y `http://localhost:3000/pedidos/<id>`.
- Código HTTP esperado: `200 OK` (`GET /ventas`, `PATCH /ventas/{id}/estado`, `POST /plantillas-whatsapp/{id}/renderizar`), `201 Created` (`POST /ventas`, `POST /notas-credito`), `409 Conflict` (`MD-VENT-001` ante reenvío con misma clave) y `400 Bad Request` (`MD-VENT-006` si la NC excede el saldo).
