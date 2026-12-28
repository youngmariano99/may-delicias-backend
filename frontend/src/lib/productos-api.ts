import { apiGet, apiPost } from "@/lib/api";

export interface Categoria {
  id: number;
  nombre: string;
  creado_en: string;
  actualizado_en: string;
  eliminado_en: string | null;
}

export interface Insumo {
  id: number;
  external_id: string | null;
  nombre: string;
  unidad_medida: string;
  proveedor_habitual_id: number | null;
  costo_reposicion: string;
  creado_en: string;
  actualizado_en: string;
  eliminado_en: string | null;
}

export interface Producto {
  id: number;
  sku: string;
  nombre: string;
  categoria_id: number;
  precio_venta: string;
  costo_unitario_manual: string | null;
  rinde_unidades: string | null;
  controla_stock: boolean;
  stock_actual: string;
  costo_vigente: string | null;
  margen_pct: string | null;
  creado_en: string;
  actualizado_en: string;
  eliminado_en: string | null;
}

export interface ProductoCreatePayload {
  sku: string;
  nombre: string;
  categoria_id: number;
  precio_venta: string;
  costo_unitario_manual: string | null;
  rinde_unidades: string | null;
  controla_stock: boolean;
  stock_actual: string;
}

export interface RecetaInsumoCreatePayload {
  insumo_id: number;
  cantidad_tanda: string | null;
  merma_pct: string;
}

export interface RecetaInsumoResponse {
  id: number;
  producto_id: number;
  insumo_id: number;
  insumo_nombre: string | null;
  insumo_unidad_medida: string | null;
  insumo_costo_reposicion: string | null;
  cantidad_tanda: string | null;
  merma_pct: string;
  nivel: 1 | 2;
  creado_en: string;
  actualizado_en: string;
}

export function listarProductos(
  categoriaId?: number,
  signal?: AbortSignal
): Promise<Producto[]> {
  const query = categoriaId ? `?categoria_id=${categoriaId}` : "";
  return apiGet<Producto[]>(`/productos${query}`, { signal });
}

export function crearProducto(payload: ProductoCreatePayload): Promise<Producto> {
  return apiPost<Producto>("/productos", payload);
}

export function listarCategorias(signal?: AbortSignal): Promise<Categoria[]> {
  return apiGet<Categoria[]>("/categorias", { signal });
}

export function crearCategoria(nombre: string): Promise<Categoria> {
  return apiPost<Categoria>("/categorias", { nombre: nombre.trim() });
}

export function listarInsumos(signal?: AbortSignal): Promise<Insumo[]> {
  return apiGet<Insumo[]>("/insumos", { signal });
}

export function agregarInsumoReceta(
  productoId: number,
  payload: RecetaInsumoCreatePayload
): Promise<RecetaInsumoResponse> {
  return apiPost<RecetaInsumoResponse>(`/productos/${productoId}/receta`, payload);
}

/**
 * Normaliza entradas numéricas de formulario (acepta coma o punto decimal)
 * a formato decimal estándar para Pydantic v2 (Decimal).
 */
export function normalizarDecimalEntrada(valor: string): string {
  return valor.trim().replace(",", ".");
}

export function esNumeroDecimalValido(valor: string): boolean {
  const normalizado = normalizarDecimalEntrada(valor);
  if (!normalizado) return false;
  return /^\d+(\.\d{1,4})?$/.test(normalizado);
}

export function formatearMoneda(valor: string | number | null | undefined): string {
  if (valor === null || valor === undefined || valor === "") {
    return "—";
  }
  const numero = Number(valor);
  if (!Number.isFinite(numero)) {
    return "—";
  }
  return new Intl.NumberFormat("es-AR", {
    style: "currency",
    currency: "ARS",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(numero);
}

export function formatearPorcentaje(valor: string | number | null | undefined): string {
  if (valor === null || valor === undefined || valor === "") {
    return "—";
  }
  const numero = Number(valor);
  if (!Number.isFinite(numero)) {
    return "—";
  }
  return `${numero.toFixed(1)}%`;
}
