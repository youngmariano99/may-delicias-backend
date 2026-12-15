# ROLES.md — Seguridad, Roles y Control de Acceso (May Delicias)

> **Paradigma:** Single-Tenant (PostgreSQL 15+ / FastAPI / SQLAlchemy 2.0) | **Estrategia:** Acceso unificado en MVP + Arquitectura preparada para RBAC (`dueno` / `empleado`) con JWT en Fase Posterior.

---

## 1. Listado y Descripción de Roles del Sistema

### Roles Activos (Alcance MVP)
* **`operador_confianza` (Operador Único / Administrador — Activo en MVP):**
  * **Quién lo usa:** El administrador técnico y la responsable operativa del negocio.
  * **Alcance:** Acceso total a todos los módulos operativos (pedidos, catálogo, insumos, recetas, proveedores, compras, clientes, reportes y configuración de marca).
  * **Restricción de integridad:** Aun con acceso total, el sistema bloquea a nivel de lógica y base de datos el borrado físico de registros maestros (se aplica *Soft Delete*) y cualquier modificación o eliminación de registros históricos/contables (*Append-Only*).

### Roles Planificados (Fase Posterior — Preparación Arquitectónica)
* **`dueno` (Propietario — Fase 2):** Hereda el 100% de los permisos de `operador_confianza`, incluyendo gestión de usuarios, modificación de costos/recetas, emisión de notas de crédito, ajustes manuales de stock y configuración de marca.
* **`empleado` (Operador de Mostrador/Pedidos — Fase 2):** Acceso restringido exclusivamente a la operación diaria: carga de pedidos, cambio de estado de entrega/cobro, consulta de catálogo y uso de plantillas de WhatsApp. **Sin acceso** a costos de insumos, márgenes de ganancia, tablero financiero, carga masiva `Staging`, anulaciones (`notas_credito`) ni configuración de marca.

---

## 2. Matriz de Permisos (Roles vs. Entidades/Casos de Uso)

**Convenciones:** `C` = Crear | `R` = Leer | `U` = Actualizar | `SD` = Soft Delete (`eliminado_en`) | `—` = Sin acceso / Prohibido por arquitectura.

| Entidad / Módulo | Ciclo de Vida | `operador_confianza` *(MVP)* | `dueno` *(Fase 2)* | `empleado` *(Fase 2)* | Regla de Negocio / Límite |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **`categorias`** | Soft Delete | `C, R, U, SD` | `C, R, U, SD` | `R` | Creación inline permitida en alta de producto. |
| **`productos`** | Soft Delete | `C, R, U, SD` | `C, R, U, SD` | `R` *(sin costos)* | `empleado` solo visualiza `precio_venta` y disponibilidad. |
| **`insumos`** | Soft Delete | `C, R, U, SD` | `C, R, U, SD` | `—` | Actualizar `costo_reposicion` dispara recálculo de recetas. |
| **`receta_insumos`** | Relación N:M | `C, R, U, D` | `C, R, U, D` | `—` | Permite carga progresiva (`cantidad_tanda` opcional). |
| **`proveedores`** | Soft Delete | `C, R, U, SD` | `C, R, U, SD` | `—` | Acceso exclusivo a gestión de compras y precios. |
| **`clientes`** | Soft Delete | `C, R, U, SD` | `C, R, U, SD` | `C, R, U` | `empleado` no puede desactivar clientes. |
| **`ventas`** | Append-Only | `C, R, U(estados)` | `C, R, U(estados)` | `C, R, U(estados)` | **Prohibido `DELETE`**. Solo se actualizan `estado_pedido`, `estado_pago` y `medio_pago`. |
| **`venta_items`** | Append-Only | `C, R` | `C, R` | `C, R` *(sin costo)* | **Inmutable**. `precio_unitario` y `costo_unitario` congelados al crear. |
| **`notas_credito`** | Append-Only | `C, R` | `C, R` | `—` | Único mecanismo válido para anular ventas total o parcialmente. |
| **`movimientos_stock`** | Append-Only | `C, R` | `C, R` | `R` | Salidas automáticas por venta; ajustes manuales solo `operador_confianza`/`dueno`. |
| **`compras`** | Append-Only | `C, R` | `C, R` | `—` | Registro simple de egresos; sin borrado físico. |
| **`historial_precios_insumo`** | Append-Only | `C, R` | `C, R` | `—` | Generado automáticamente al actualizar precios o cargar compras. |
| **`staging_precios_proveedor`** | Temporal ETL | `C, R, D(lote)` | `C, R, D(lote)` | `—` | Uso exclusivo para importación masiva y limpieza previa al `UPSERT`. |
| **`configuracion_marca`** | Registro Único | `R, U` | `R, U` | `R` | Restringido a `id = 1`. |
| **`plantillas_whatsapp`** | Soft Delete | `C, R, U, SD` | `C, R, U, SD` | `R` | `empleado` solo puede leer/disparar mensajes, no editar plantillas. |
| **Tablero de Control (Reportes)** | Solo Lectura | `R` | `R` | `—` | Expone márgenes, costos congelados y ganancia neta. |

---

## 3. Reglas y Configuración de Aislamiento de Datos

Al ser una arquitectura **Single-Tenant**, el aislamiento no separa empresas distintas, sino que protege:
1. **Registros activos vs. desactivados (*Soft Delete*).**
2. **Inmutabilidad de registros históricos (*Append-Only*).**
3. **Separación de visibilidad sensible (costos y márgenes) en la capa de API/Servicios.**

### 3.1 Aislamiento de Borrado Lógico (Capa Repository — SQLAlchemy 2.0)
Toda consulta de lectura operativa sobre tablas maestras debe filtrar obligatoriamente `eliminado_en IS NULL` mediante consultas parametrizadas:

```python
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.producto import Producto

def listar_productos_activos(db: Session, categoria_id: int | None = None) -> list[Producto]:
    stmt = select(Producto).where(Producto.eliminado_en.is_(None))
    if categoria_id is not None:
        stmt = stmt.where(Producto.categoria_id == categoria_id)
    return list(db.scalars(stmt).all())
```

### 3.2 Protección de Inmutabilidad (*Append-Only* en PostgreSQL / Services)
* Ningún repositorio de `ventas`, `venta_items`, `notas_credito`, `movimientos_stock`, `compras` ni `historial_precios_insumo` puede exponer métodos `delete()`.
* En `ventas`, el método `actualizar_estado()` restringe explícitamente los campos mutables a `estado_pedido`, `estado_pago`, `medio_pago` y `monto_sena`, impidiendo alterar `total`, `base_imponible`, `iva_21` o `clave_idempotencia`.
* Todas las llaves foráneas hacia tablas maestras utilizan `ON DELETE RESTRICT` para impedir borrados en cascada accidentales.

### 3.3 Plantilla de Autorización por Dependencia (FastAPI — Preparado para Fase 2 JWT/RBAC)
En el MVP, la dependencia permite el paso del operador de confianza; en Fase 2 se activa la validación de token JWT y rol sin modificar los `Services` ni `Repositories`:

```python
from fastapi import Depends, HTTPException, status

def requerir_roles(roles_permitidos: list[str]):
    def verificador(usuario_actual = Depends(obtener_usuario_actual)):
        if usuario_actual.rol not in roles_permitidos:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tenés permisos para realizar esta acción."
            )
        return usuario_actual
    return verificador

# Ejemplo de uso en Router (Fase 2):
# @router.post("/notas-credito", dependencies=[Depends(requerir_roles(["dueno"]))])
# @router.get("/reportes/rentabilidad", dependencies=[Depends(requerir_roles(["dueno"]))])
```

### 3.4 Sanitización de Respuestas (Proyección de DTOs en Pydantic v2)
Para evitar fugas de datos sensibles cuando se habilite el rol `empleado`, las respuestas se proyectan mediante esquemas diferenciados:
* `ProductoResponsePublico`: expone `id`, `sku`, `nombre`, `categoria_id`, `precio_venta`, `stock_actual`.
* `ProductoResponseAdmin`: hereda el anterior y agrega `costo_unitario_manual`, `costo_receta_calculado` y `margen_pct`.