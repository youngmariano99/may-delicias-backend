import { apiDelete, apiGet, apiPatch, apiPost } from "@/lib/api";
import type { Cliente, MedioPago, PlantillaWhatsapp } from "@/lib/pedidos-api";
import type { Insumo } from "@/lib/productos-api";

// --- Reportes (Tablero) ---
export interface ResumenFinanciero {
  desde: string;
  hasta: string;
  cantidad_ventas: number;
  ventas_brutas: string;
  total_notas_credito: string;
  ventas_cobradas_netas: string;
  saldo_pendiente_cobro: string;
  costo_historico_vendido: string;
  total_compras: string;
  cantidad_compras: number;
  ganancia_bruta_historica: string;
  ganancia_neta_estimada: string;
}

export interface ProductoRankingItem {
  producto_id: number;
  sku: string;
  nombre: string;
  unidades_vendidas: string;
  ingresos_brutos: string;
  costo_historico: string;
  margen_total: string;
  margen_pct: string | null;
}

export interface RankingProductosResponse {
  desde: string;
  hasta: string;
  ordenar_por: "margen" | "volumen";
  productos: ProductoRankingItem[];
}

export function calcularRangoPeriodo(periodo: "semanal" | "mensual"): {
  desde: string;
  hasta: string;
} {
  const hoy = new Date();
  const inicio = new Date(hoy);
  inicio.setDate(hoy.getDate() - (periodo === "semanal" ? 6 : 29));
  const formatoIso = (d: Date) => d.toISOString().slice(0, 10);
  return { desde: formatoIso(inicio), hasta: formatoIso(hoy) };
}

export function obtenerResumenFinanciero(
  desde: string,
  hasta: string,
  signal?: AbortSignal
): Promise<ResumenFinanciero> {
  return apiGet<ResumenFinanciero>(`/reportes/resumen?desde=${desde}&hasta=${hasta}`, { signal });
}

export function obtenerRankingProductos(
  desde: string,
  hasta: string,
  ordenarPor: "margen" | "volumen",
  limit = 10,
  signal?: AbortSignal
): Promise<RankingProductosResponse> {
  return apiGet<RankingProductosResponse>(
    `/reportes/ranking?desde=${desde}&hasta=${hasta}&ordenar_por=${ordenarPor}&limit=${limit}`,
    { signal }
  );
}

// --- Insumos, Impacto y Staging ---
export interface ProductoAfectadoImpacto {
  producto_id: number;
  sku: string;
  nombre: string;
  precio_venta: string;
  costo_actual: string | null;
  costo_proyectado: string | null;
  diferencia_costo: string | null;
  margen_actual_pct: string | null;
  margen_proyectado_pct: string | null;
}

export interface ImpactoPrecioInsumo {
  insumo_id: number;
  insumo_nombre: string;
  costo_actual: string;
  nuevo_costo: string;
  productos_afectados: ProductoAfectadoImpacto[];
}

export interface HistorialPrecioInsumo {
  id: number;
  insumo_id: number;
  insumo_nombre: string | null;
  insumo_unidad_medida: string | null;
  proveedor_id: number | null;
  proveedor_nombre: string | null;
  compra_id: number | null;
  compra_fecha: string | null;
  compra_descripcion: string | null;
  precio_unitario: string;
  registrado_en: string;
}

export interface StagingFilaInput {
  external_id_raw: string | null;
  nombre_raw: string | null;
  precio_raw: string | null;
  proveedor_raw: string | null;
}

export interface StagingFilaValidada {
  id: number;
  external_id_raw: string | null;
  external_id_limpio: string | null;
  nombre_raw: string | null;
  nombre_limpio: string | null;
  precio_raw: string | null;
  precio_decimal: string | null;
  proveedor_raw: string | null;
  proveedor_limpio: string | null;
  es_valida: boolean;
  errores: string[];
  cargado_en: string;
}

export interface StagingResumen {
  total_filas: number;
  total_validas: number;
  total_observadas: number;
  filas_validas: StagingFilaValidada[];
  filas_observadas: StagingFilaValidada[];
}

export interface StagingProcesarResponse {
  total_procesadas: number;
  creados: number;
  actualizados: number;
  sin_cambios: number;
  historial_registrado: number;
  filas_staging_limpiadas: number;
}

export function crearInsumo(payload: {
  external_id?: string | null;
  nombre: string;
  unidad_medida: string;
  proveedor_habitual_id?: number | null;
  costo_reposicion: string;
}): Promise<Insumo> {
  return apiPost<Insumo>("/insumos", payload);
}

export function actualizarCostoInsumo(
  insumoId: number,
  costoReposicion: string
): Promise<Insumo> {
  return apiPatch<Insumo>(`/insumos/${insumoId}`, { costo_reposicion: costoReposicion });
}

export function previsualizarImpactoInsumo(
  insumoId: number,
  nuevoCosto: string,
  signal?: AbortSignal
): Promise<ImpactoPrecioInsumo> {
  return apiGet<ImpactoPrecioInsumo>(
    `/insumos/${insumoId}/productos-afectados?nuevo_costo=${encodeURIComponent(nuevoCosto)}`,
    { signal }
  );
}

export function obtenerResumenStaging(signal?: AbortSignal): Promise<StagingResumen> {
  return apiGet<StagingResumen>("/insumos/staging", { signal });
}

export function ingestarStaging(filas: StagingFilaInput[]): Promise<StagingResumen> {
  return apiPost<StagingResumen>("/insumos/staging", { filas });
}

export function validarStaging(): Promise<StagingResumen> {
  return apiPost<StagingResumen>("/insumos/staging/validar", {});
}

export function procesarStaging(): Promise<StagingProcesarResponse> {
  return apiPost<StagingProcesarResponse>("/insumos/staging/procesar", {});
}

// --- Proveedores ---
export interface Proveedor {
  id: number;
  nombre: string;
  contacto: string | null;
  rubro: string | null;
  notas: string | null;
  creado_en: string;
  actualizado_en: string;
  eliminado_en: string | null;
}

export function listarProveedores(signal?: AbortSignal): Promise<Proveedor[]> {
  return apiGet<Proveedor[]>("/proveedores", { signal });
}

export function crearProveedor(payload: {
  nombre: string;
  contacto?: string | null;
  rubro?: string | null;
  notas?: string | null;
}): Promise<Proveedor> {
  return apiPost<Proveedor>("/proveedores", payload);
}

export function actualizarProveedor(
  id: number,
  payload: { nombre?: string; contacto?: string | null; rubro?: string | null; notas?: string | null }
): Promise<Proveedor> {
  return apiPatch<Proveedor>(`/proveedores/${id}`, payload);
}

export function eliminarProveedor(id: number): Promise<void> {
  return apiDelete(`/proveedores/${id}`);
}

export function listarHistorialProveedor(
  proveedorId: number,
  signal?: AbortSignal
): Promise<HistorialPrecioInsumo[]> {
  return apiGet<HistorialPrecioInsumo[]>(`/proveedores/${proveedorId}/historial-precios`, {
    signal,
  });
}

// --- Compras ---
export interface Compra {
  id: number;
  fecha: string;
  proveedor_id: number | null;
  proveedor_nombre: string | null;
  descripcion: string;
  monto_total: string;
  medio_pago: MedioPago | string;
  creado_en: string;
  precios_actualizados: number;
}

export function listarCompras(
  proveedorId?: number,
  signal?: AbortSignal
): Promise<Compra[]> {
  const query = proveedorId ? `?proveedor_id=${proveedorId}&limit=100` : "?limit=100";
  return apiGet<Compra[]>(`/compras${query}`, { signal });
}

export function registrarCompra(payload: {
  fecha?: string | null;
  proveedor_id?: number | null;
  descripcion: string;
  monto_total: string;
  medio_pago: MedioPago;
  actualizaciones_precios?: { insumo_id: number; precio_unitario: string }[];
}): Promise<Compra> {
  return apiPost<Compra>("/compras", payload);
}

// --- Clientes ---
export function buscarClientes(q: string, signal?: AbortSignal): Promise<Cliente[]> {
  const query = q.trim() ? `?q=${encodeURIComponent(q.trim())}&limit=100` : "?limit=100";
  return apiGet<Cliente[]>(`/clientes${query}`, { signal });
}

export function crearCliente(payload: {
  nombre: string;
  whatsapp?: string | null;
  notas?: string | null;
}): Promise<Cliente> {
  return apiPost<Cliente>("/clientes", payload);
}

export function actualizarCliente(
  id: number,
  payload: { nombre?: string; whatsapp?: string | null; notas?: string | null }
): Promise<Cliente> {
  return apiPatch<Cliente>(`/clientes/${id}`, payload);
}

export function eliminarCliente(id: number): Promise<void> {
  return apiDelete(`/clientes/${id}`);
}

// --- Configuración de Marca y Plantillas WhatsApp ---
export type DiaSemana =
  | "lunes"
  | "martes"
  | "miercoles"
  | "jueves"
  | "viernes"
  | "sabado"
  | "domingo";

export interface HorarioDia {
  abierto: boolean;
  apertura?: string | null;
  cierre?: string | null;
}

export interface ConfiguracionMarca {
  id: 1;
  nombre_negocio: string;
  logo_url: string | null;
  horarios: Partial<Record<DiaSemana, HorarioDia>>;
  actualizado_en: string;
}

export function obtenerConfiguracionMarca(signal?: AbortSignal): Promise<ConfiguracionMarca> {
  return apiGet<ConfiguracionMarca>("/configuracion/marca", { signal });
}

export function actualizarConfiguracionMarca(payload: {
  nombre_negocio?: string;
  logo_url?: string | null;
  horarios?: Partial<Record<DiaSemana, HorarioDia>>;
}): Promise<ConfiguracionMarca> {
  return apiPatch<ConfiguracionMarca>("/configuracion/marca", payload);
}

export function crearPlantillaWhatsapp(payload: {
  nombre: string;
  evento: "CONFIRMACION" | "LISTO" | "SENA" | "OTRO";
  contenido: string;
}): Promise<PlantillaWhatsapp> {
  return apiPost<PlantillaWhatsapp>("/plantillas-whatsapp", payload);
}

export function actualizarPlantillaWhatsapp(
  id: number,
  payload: {
    nombre?: string;
    evento?: "CONFIRMACION" | "LISTO" | "SENA" | "OTRO";
    contenido?: string;
  }
): Promise<PlantillaWhatsapp> {
  return apiPatch<PlantillaWhatsapp>(`/plantillas-whatsapp/${id}`, payload);
}

export function eliminarPlantillaWhatsapp(id: number): Promise<void> {
  return apiDelete(`/plantillas-whatsapp/${id}`);
}
