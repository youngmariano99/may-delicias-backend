import { apiGet, apiPatch, apiPost } from "@/lib/api";

export type EstadoPedido = "PENDIENTE" | "ENTREGADO" | "CANCELADO";
export type EstadoPago = "PENDIENTE" | "SENA" | "PAGADO";
export type CanalOrigen = "WHATSAPP" | "MESSENGER" | "MOSTRADOR";
export type MedioPago = "EFECTIVO" | "MERCADO_PAGO" | "CUENTA_DNI" | "TRANSFERENCIA";

export interface VentaItem {
  id: number;
  venta_id: number;
  producto_id: number;
  cantidad: string;
  precio_unitario: string;
  costo_unitario: string;
}

export interface Venta {
  id: number;
  clave_idempotencia: string;
  cliente_id: number | null;
  cliente_ocasional_nombre: string | null;
  canal_origen: CanalOrigen | string;
  fecha_entrega: string | null;
  estado_pedido: EstadoPedido;
  estado_pago: EstadoPago;
  medio_pago: MedioPago | null;
  monto_sena: string;
  tipo_comprobante: string;
  base_imponible: string;
  iva_21: string;
  total: string;
  observaciones: string | null;
  creado_en: string;
  items: VentaItem[];
}

export interface VentaItemCreatePayload {
  producto_id: number;
  cantidad: string;
}

export interface VentaCreatePayload {
  clave_idempotencia: string;
  cliente_id: number | null;
  cliente_ocasional_nombre: string | null;
  canal_origen: CanalOrigen;
  fecha_entrega: string | null;
  estado_pedido: EstadoPedido;
  estado_pago: EstadoPago;
  medio_pago: MedioPago | null;
  monto_sena: string;
  tipo_comprobante: "TICKET_X";
  observaciones: string | null;
  items: VentaItemCreatePayload[];
}

export interface VentaEstadoUpdatePayload {
  estado_pedido?: EstadoPedido;
  estado_pago?: EstadoPago;
  medio_pago?: MedioPago | null;
  monto_sena?: string;
}

export interface Cliente {
  id: number;
  nombre: string;
  whatsapp: string | null;
  notas: string | null;
  creado_en: string;
  actualizado_en: string;
  eliminado_en: string | null;
}

export interface NotaCredito {
  id: number;
  venta_id: number;
  monto: string;
  motivo: string;
  creado_en: string;
}

export interface NotaCreditoCreatePayload {
  venta_id: number;
  monto: string;
  motivo: string;
}

export interface PlantillaWhatsapp {
  id: number;
  nombre: string;
  evento: string;
  contenido: string;
  creado_en: string;
  actualizado_en: string;
  eliminado_en: string | null;
}

export interface PlantillaRenderResponse {
  plantilla_id: number;
  plantilla_nombre: string;
  evento: string;
  mensaje_renderizado: string;
  whatsapp_url: string;
}

export const ETIQUETAS_ESTADO_PEDIDO: Record<EstadoPedido, string> = {
  PENDIENTE: "Pendiente",
  ENTREGADO: "Entregado",
  CANCELADO: "Cancelado",
};

export const ETIQUETAS_ESTADO_PAGO: Record<EstadoPago, string> = {
  PENDIENTE: "Pendiente",
  SENA: "Seña",
  PAGADO: "Pagado",
};

export const ETIQUETAS_MEDIO_PAGO: Record<MedioPago, string> = {
  EFECTIVO: "Efectivo",
  MERCADO_PAGO: "Mercado Pago",
  CUENTA_DNI: "Cuenta DNI",
  TRANSFERENCIA: "Transferencia",
};

export const ETIQUETAS_CANAL: Record<CanalOrigen, string> = {
  WHATSAPP: "WhatsApp",
  MESSENGER: "Messenger",
  MOSTRADOR: "Mostrador",
};

export interface FiltrosVentas {
  estado_pedido?: EstadoPedido | "";
  estado_pago?: EstadoPago | "";
  limit?: number;
}

export function listarVentas(
  filtros: FiltrosVentas = {},
  signal?: AbortSignal
): Promise<Venta[]> {
  const params = new URLSearchParams();
  if (filtros.estado_pedido) params.set("estado_pedido", filtros.estado_pedido);
  if (filtros.estado_pago) params.set("estado_pago", filtros.estado_pago);
  if (filtros.limit) params.set("limit", String(filtros.limit));
  const query = params.toString();
  return apiGet<Venta[]>(query ? `/ventas?${query}` : "/ventas", { signal });
}

export function obtenerVenta(ventaId: number, signal?: AbortSignal): Promise<Venta> {
  return apiGet<Venta>(`/ventas/${ventaId}`, { signal });
}

export function crearVenta(payload: VentaCreatePayload): Promise<Venta> {
  return apiPost<Venta>("/ventas", payload);
}

export function actualizarEstadoVenta(
  ventaId: number,
  payload: VentaEstadoUpdatePayload
): Promise<Venta> {
  return apiPatch<Venta>(`/ventas/${ventaId}/estado`, payload);
}

export function listarClientes(signal?: AbortSignal): Promise<Cliente[]> {
  return apiGet<Cliente[]>("/clientes?limit=200", { signal });
}

export function listarNotasCreditoPorVenta(
  ventaId: number,
  signal?: AbortSignal
): Promise<NotaCredito[]> {
  return apiGet<NotaCredito[]>(`/notas-credito?venta_id=${ventaId}`, { signal });
}

export function emitirNotaCredito(payload: NotaCreditoCreatePayload): Promise<NotaCredito> {
  return apiPost<NotaCredito>("/notas-credito", payload);
}

export function listarPlantillasWhatsapp(
  signal?: AbortSignal
): Promise<PlantillaWhatsapp[]> {
  return apiGet<PlantillaWhatsapp[]>("/plantillas-whatsapp", { signal });
}

export function renderizarPlantillaWhatsapp(
  plantillaId: number,
  ventaId: number,
  signal?: AbortSignal
): Promise<PlantillaRenderResponse> {
  return apiPost<PlantillaRenderResponse>(
    `/plantillas-whatsapp/${plantillaId}/renderizar`,
    { venta_id: ventaId },
    { signal }
  );
}

export function generarClaveIdempotencia(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `ped-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export function formatearFechaHora(iso: string | null | undefined): string {
  if (!iso) return "Sin fecha";
  const fecha = new Date(iso);
  if (Number.isNaN(fecha.getTime())) return "Sin fecha";
  return new Intl.DateTimeFormat("es-AR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(fecha);
}

export function resolverNombreCliente(
  venta: Venta,
  clientesPorId: Map<number, Cliente>
): string {
  if (venta.cliente_id !== null) {
    return clientesPorId.get(venta.cliente_id)?.nombre ?? `Cliente #${venta.cliente_id}`;
  }
  return venta.cliente_ocasional_nombre ?? "Mostrador";
}
