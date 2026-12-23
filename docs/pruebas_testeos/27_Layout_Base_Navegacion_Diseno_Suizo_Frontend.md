# Prueba Manual #27 — Layout Base, Navegación y Sistema de Diseño Suizo (Frontend)

- **Tag:** Frontend
- **Ticket / Actividad:** Inicializar proyecto Next.js + TypeScript + Tailwind y tokens de Diseño Suizo
- **Módulo:** Frontend Core
- **Componente principal:** `frontend/src/app/layout.tsx`, `frontend/src/lib/api.ts`, `frontend/src/components/AppShell.tsx`

---

## Prerrequisitos

1. Tener el backend FastAPI corriendo en `http://localhost:8000` (con PostgreSQL activo) para validar el escenario `200 OK` en `/configuracion`.
2. Copiar `frontend/.env.example` a `frontend/.env.local` (por defecto `NEXT_PUBLIC_API_URL=http://localhost:8000`).
3. Instalar dependencias y levantar el servidor de desarrollo frontend:
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

---

## Datos de prueba

- No requiere datos semilla adicionales (`N/A` — 0 registros).
- URL base frontend: `http://localhost:3000`.
- Endpoint verificado en vivo: `GET http://localhost:8000/health`.

---

## Pasos

1. **Verificación de Diseño Suizo en Escritorio (`1280px`):**
   - Abrir `http://localhost:3000` en el navegador con viewport `1280x800`.
   - Comprobar que se aplica el fondo gris profundo (`#0D0F12` / `#15181E`), texto claro de alto contraste (WCAG AA >= 4.5:1) y un único color de acento (`#F59E0B`) reservado para el enlace activo y el botón principal (`Nuevo Pedido`).
   - Recorrer en la barra lateral izquierda las 8 rutas del `SITEMAP`: `/`, `/pedidos`, `/productos`, `/insumos`, `/proveedores`, `/compras`, `/clientes` y `/configuracion`. Verificar que ninguna arroja `404` ni genera scroll horizontal.
2. **Verificación Mobile-First (`375px`):**
   - Activar DevTools en modo responsive a `375x812`.
   - Comprobar que desaparece la barra lateral fija, aparece la barra superior con botón `Menú` y la barra inferior con 4 accesos rápidos (`Tablero`, `Pedidos`, `Productos`, `Insumos`) + `Más`.
   - Pulsar `Menú` (o `Más`) y verificar que el cajón lateral lista las 8 rutas completas del `SITEMAP`, navega correctamente al hacer clic y se cierra al presionar `Escape` o el botón cerrar, sin desbordamiento horizontal.
3. **Verificación de conectividad `GET /health` en `/configuracion` (Backend activo):**
   - Navegar a `http://localhost:3000/configuracion`.
   - Observar la tarjeta **Estado del Sistema** y pulsar el botón **Verificar conexión**.
4. **Verificación de manejo de errores `MD-XXXX-NNN` (Backend detenido o BD caída):**
   - Detener el servidor FastAPI (o PostgreSQL) y volver a pulsar **Verificar conexión** en `http://localhost:3000/configuracion`.
   - Comprobar que no se abre ningún `alert()` nativo del navegador ni se muestran stack traces ni mensajes crudos (`Failed to fetch`).

---

## Resultado esperado

- **Mensaje visible (backend conectado):** `Conectado`, `database: connected` y el entorno activo (`development`).
- **Mensaje visible (backend/BD inaccesible):** Banner inline con código `MD-CORE-002` y mensaje `"El servicio no puede conectarse con la base de datos en este momento."` junto al botón `Reintentar`.
- **Dónde verificar:** `http://localhost:3000` (navegación completa en `375px` y `1280px`) y `http://localhost:3000/configuracion` (indicador **Estado del Sistema**).
- **Código HTTP esperado:** `200` en `GET /health` cuando el backend y PostgreSQL están activos; `503` (o error de red normalizado a `MD-CORE-002`) cuando están caídos.
