import { CATALOGO_ERRORES_MD, type ErrorAmigable } from "@/lib/errors";
import {
  esNumeroDecimalValido,
  normalizarDecimalEntrada,
  type Insumo,
} from "@/lib/productos-api";

export type ModoReceta = "ninguna" | "nivel1" | "nivel2";

export interface RecetaItemDraft {
  insumoId: number;
  cantidadTanda: string;
  mermaPct: string;
}

export interface EstimacionBatch {
  costoTanda: number;
  costoUnitario: number;
  margenPct: number | null;
}

export interface DatosFormularioProducto {
  sku: string;
  nombre: string;
  categoriaId: string;
  precioVenta: string;
  costoManual: string;
  controlaStock: boolean;
  stockActual: string;
  modoReceta: ModoReceta;
  rindeUnidades: string;
  itemsReceta: readonly RecetaItemDraft[];
}

function crearErrorCatalogo(codigo: keyof typeof CATALOGO_ERRORES_MD): ErrorAmigable {
  return {
    codigo,
    mensaje: CATALOGO_ERRORES_MD[codigo],
    requestId: null,
  };
}

/**
 * Valida entradas del alta de producto usando exclusivamente códigos de docs/ERRORS.md.
 */
export function validarFormularioProducto(
  datos: DatosFormularioProducto
): ErrorAmigable | null {
  if (
    !datos.sku.trim() ||
    !datos.nombre.trim() ||
    !datos.categoriaId ||
    !esNumeroDecimalValido(datos.precioVenta)
  ) {
    return crearErrorCatalogo("MD-CORE-001");
  }

  if (datos.costoManual.trim() !== "" && !esNumeroDecimalValido(datos.costoManual)) {
    return crearErrorCatalogo("MD-CORE-001");
  }

  if (
    datos.controlaStock &&
    datos.stockActual.trim() !== "" &&
    !esNumeroDecimalValido(datos.stockActual)
  ) {
    return crearErrorCatalogo("MD-CORE-001");
  }

  if (datos.modoReceta === "nivel2") {
    if (
      datos.itemsReceta.length === 0 ||
      !esNumeroDecimalValido(datos.rindeUnidades) ||
      Number(normalizarDecimalEntrada(datos.rindeUnidades)) <= 0
    ) {
      return crearErrorCatalogo("MD-PROD-007");
    }

    for (const item of datos.itemsReceta) {
      if (
        !esNumeroDecimalValido(item.cantidadTanda) ||
        Number(normalizarDecimalEntrada(item.cantidadTanda)) <= 0
      ) {
        return crearErrorCatalogo("MD-PROD-007");
      }

      const mermaNorm =
        item.mermaPct.trim() === "" ? "0" : normalizarDecimalEntrada(item.mermaPct);
      const mermaNum = Number(mermaNorm);
      if (!/^\d+(\.\d{1,2})?$/.test(mermaNorm) || mermaNum < 0 || mermaNum >= 100) {
        return crearErrorCatalogo("MD-PROD-006");
      }
    }
  }

  return null;
}

/**
 * Previsualización de Batch Costing (misma fórmula determinista que CosteoService).
 */
export function calcularEstimacionBatch(
  items: readonly RecetaItemDraft[],
  insumosPorId: Map<number, Insumo>,
  rindeUnidades: string,
  precioVenta: string
): EstimacionBatch | null {
  if (items.length === 0 || !esNumeroDecimalValido(rindeUnidades)) {
    return null;
  }
  const rinde = Number(normalizarDecimalEntrada(rindeUnidades));
  if (rinde <= 0) return null;

  let costoTanda = 0;
  for (const item of items) {
    const insumo = insumosPorId.get(item.insumoId);
    if (!insumo || !esNumeroDecimalValido(item.cantidadTanda)) {
      return null;
    }
    const cantidad = Number(normalizarDecimalEntrada(item.cantidadTanda));
    const merma =
      item.mermaPct.trim() === "" ? 0 : Number(normalizarDecimalEntrada(item.mermaPct));
    if (cantidad <= 0 || !Number.isFinite(merma) || merma < 0 || merma >= 100) {
      return null;
    }
    costoTanda += (cantidad / (1 - merma / 100)) * Number(insumo.costo_reposicion);
  }

  const costoUnitario = costoTanda / rinde;
  const precio = esNumeroDecimalValido(precioVenta)
    ? Number(normalizarDecimalEntrada(precioVenta))
    : 0;
  const margenPct = precio > 0 ? ((precio - costoUnitario) / precio) * 100 : null;

  return { costoTanda, costoUnitario, margenPct };
}
