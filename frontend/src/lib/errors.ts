/**
 * Catálogo oficial de códigos de error MD-XXXX-NNN alineado con docs/ERRORS.md.
 * Garantiza mensajes amigables al usuario sin exponer detalles técnicos ni stack traces.
 */
export const CATALOGO_ERRORES_MD = {
  // Core, Validación e Infraestructura
  "MD-CORE-001": "Algunos datos ingresados no son válidos. Revisá los campos marcados.",
  "MD-CORE-002": "El servicio no puede conectarse con la base de datos en este momento.",
  "MD-CORE-003": "Ocurrió un error inesperado al procesar la operación. Intentá nuevamente.",
  "MD-CORE-004": "El registro solicitado no existe o fue desactivado.",

  // Productos, Categorías y Recetas Progresivas
  "MD-PROD-001": "Ya existe un producto registrado con ese código SKU.",
  "MD-PROD-002": "La categoría seleccionada no existe o fue desactivada.",
  "MD-PROD-003": "Ya existe una categoría con ese nombre.",
  "MD-PROD-004": "No se puede desactivar la categoría porque tiene productos activos asociados.",
  "MD-PROD-005": "El insumo ya forma parte de la receta de este producto.",
  "MD-PROD-006": "La merma debe ser un porcentaje entre 0% y menor a 100%.",
  "MD-PROD-007":
    "Para calcular el costo por receta, cargá las cantidades y el rendimiento de la tanda.",

  // Insumos, Proveedores y Staging ETL
  "MD-INSU-001": "Ya existe un insumo registrado con ese identificador externo.",
  "MD-INSU-002": "El proveedor seleccionado no existe o está inactivo.",
  "MD-INSU-003": "El costo de reposición no puede ser negativo.",
  "MD-INSU-004": "Se detectaron filas con precios inválidos en el archivo importado.",
  "MD-INSU-005": "No se puede desactivar el insumo porque está vinculado a recetas activas.",

  // Pedidos, Ventas y Notas de Crédito
  "MD-VENT-001": "Este pedido ya fue registrado anteriormente.",
  "MD-VENT-002": "El pedido debe incluir al menos un producto con cantidad mayor a cero.",
  "MD-VENT-003": "No hay stock suficiente para completar la venta del producto seleccionado.",
  "MD-VENT-004": "El monto de la seña no puede superar el total del pedido.",
  "MD-VENT-005": "Las ventas registradas no se pueden eliminar ni modificar en sus importes.",
  "MD-VENT-006": "El monto de la nota de crédito supera el saldo disponible de la venta.",
  "MD-VENT-007": "Transición de estado de pedido no permitida.",

  // Stock y Kardex
  "MD-STCK-001": "La cantidad del movimiento de stock no puede ser cero.",
  "MD-STCK-002": "El ajuste solicitado dejaría el stock del producto en valor negativo.",
  "MD-STCK-003": "El historial de movimientos de stock es inmutable y no puede borrarse.",

  // Clientes y Compras
  "MD-CLIC-001": "El cliente seleccionado no existe o fue desactivado.",
  "MD-CLIC-002": "El monto de la compra debe ser mayor a cero.",
  "MD-CLIC-003": "Medio de pago no reconocido por el sistema.",

  // Configuración de Marca y WhatsApp
  "MD-CONF-001": "Ya existe una plantilla de WhatsApp con ese nombre.",
  "MD-CONF-002": "El formato de horarios de apertura y cierre no es válido.",

  // Autenticación y Autorización (Fase 2)
  "MD-AUTH-001": "Credenciales incorrectas. Verificá tu usuario y contraseña.",
  "MD-AUTH-002": "Tu sesión expiró. Volvé a iniciar sesión para continuar.",
  "MD-AUTH-003": "No tenés permisos suficientes para realizar esta acción.",
} as const;

export type CodigoErrorMD = keyof typeof CATALOGO_ERRORES_MD;

export interface ErrorAmigable {
  codigo: CodigoErrorMD;
  mensaje: string;
  requestId: string | null;
}

export function esCodigoErrorMD(valor: unknown): valor is CodigoErrorMD {
  return typeof valor === "string" && Object.hasOwn(CATALOGO_ERRORES_MD, valor);
}

export function mapearStatusACodigoMD(status: number): CodigoErrorMD {
  if (status === 401) return "MD-AUTH-002";
  if (status === 403) return "MD-AUTH-003";
  if (status === 404) return "MD-CORE-004";
  if (status === 422) return "MD-CORE-001";
  if (status === 503) return "MD-CORE-002";
  return "MD-CORE-003";
}

export class ApiError extends Error {
  public readonly codigo: CodigoErrorMD;
  public readonly mensaje: string;
  public readonly status: number;
  public readonly requestId: string | null;

  constructor(params: {
    codigo: CodigoErrorMD;
    mensaje?: string;
    status: number;
    requestId?: string | null;
  }) {
    const mensajeSeguro =
      params.mensaje && params.mensaje.trim().length > 0
        ? params.mensaje.trim()
        : CATALOGO_ERRORES_MD[params.codigo];

    super(mensajeSeguro);
    this.name = "ApiError";
    this.codigo = params.codigo;
    this.mensaje = mensajeSeguro;
    this.status = params.status;
    this.requestId = params.requestId ?? null;
  }
}

/**
 * Convierte cualquier excepción capturada en un objeto seguro para UI
 * sin filtrar stack traces, URLs internas ni detalles técnicos de red.
 */
export function normalizarErrorCliente(error: unknown): ErrorAmigable {
  if (error instanceof ApiError) {
    return {
      codigo: error.codigo,
      mensaje: error.mensaje,
      requestId: error.requestId,
    };
  }

  return {
    codigo: "MD-CORE-003",
    mensaje: CATALOGO_ERRORES_MD["MD-CORE-003"],
    requestId: null,
  };
}
