"use client";

import { useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import {
  esNumeroDecimalValido,
  formatearMoneda,
  normalizarDecimalEntrada,
  type Producto,
} from "@/lib/productos-api";

export interface PedidoItemDraft {
  productoId: number;
  cantidad: string;
}

interface NuevoPedidoItemsStepProps {
  productos: readonly Producto[];
  cargandoProductos: boolean;
  items: readonly PedidoItemDraft[];
  onCambiarItems: (items: PedidoItemDraft[]) => void;
  deshabilitado?: boolean;
}

/**
 * Paso 2 de /pedidos/nuevo: carga ágil de productos, cantidades y subtotal en vivo.
 */
export function NuevoPedidoItemsStep({
  productos,
  cargandoProductos,
  items,
  onCambiarItems,
  deshabilitado = false,
}: NuevoPedidoItemsStepProps) {
  const [productoSeleccionado, setProductoSeleccionado] = useState("");
  const [cantidadInicial, setCantidadInicial] = useState("1");

  const productosPorId = new Map(productos.map((p) => [p.id, p]));

  function agregarItem() {
    const prodId = Number(productoSeleccionado);
    if (!Number.isInteger(prodId) || prodId <= 0) return;

    const cantNorm = esNumeroDecimalValido(cantidadInicial)
      ? normalizarDecimalEntrada(cantidadInicial)
      : "1";
    const cantNum = Number(cantNorm);
    if (cantNum <= 0) return;

    const existente = items.find((item) => item.productoId === prodId);
    if (existente) {
      const nuevaCantidad = Number(normalizarDecimalEntrada(existente.cantidad) || 0) + cantNum;
      onCambiarItems(
        items.map((item) =>
          item.productoId === prodId ? { ...item, cantidad: String(nuevaCantidad) } : item
        )
      );
    } else {
      onCambiarItems([...items, { productoId: prodId, cantidad: cantNorm }]);
    }

    setProductoSeleccionado("");
    setCantidadInicial("1");
  }

  function actualizarCantidad(productoId: number, valor: string) {
    onCambiarItems(
      items.map((item) =>
        item.productoId === productoId ? { ...item, cantidad: valor } : item
      )
    );
  }

  function quitarItem(productoId: number) {
    onCambiarItems(items.filter((item) => item.productoId !== productoId));
  }

  const totalEstimado = items.reduce((acum, item) => {
    const prod = productosPorId.get(item.productoId);
    if (!prod || !esNumeroDecimalValido(item.cantidad)) return acum;
    return acum + Number(prod.precio_venta) * Number(normalizarDecimalEntrada(item.cantidad));
  }, 0);

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-2 sm:grid-cols-12">
        <div className="sm:col-span-7">
          <label htmlFor="selector-producto-pedido" className="sr-only">
            Seleccionar producto
          </label>
          <select
            id="selector-producto-pedido"
            value={productoSeleccionado}
            onChange={(event) => setProductoSeleccionado(event.target.value)}
            disabled={deshabilitado || cargandoProductos}
            className="w-full border border-border-strong bg-canvas px-3 py-2.5 text-sm text-ink focus:border-accent disabled:opacity-60"
          >
            <option value="">
              {cargandoProductos ? "Cargando productos..." : "Elegí un producto del catálogo"}
            </option>
            {productos.map((prod) => (
              <option key={prod.id} value={String(prod.id)}>
                {prod.nombre} · {formatearMoneda(prod.precio_venta)}
                {prod.controla_stock ? ` (Stock: ${Number(prod.stock_actual)})` : ""}
              </option>
            ))}
          </select>
        </div>

        <div className="sm:col-span-2">
          <label htmlFor="cantidad-producto-pedido" className="sr-only">
            Cantidad
          </label>
          <input
            id="cantidad-producto-pedido"
            type="text"
            inputMode="decimal"
            value={cantidadInicial}
            onChange={(event) => setCantidadInicial(event.target.value)}
            disabled={deshabilitado}
            placeholder="Cant."
            className="swiss-num w-full border border-border-strong bg-canvas px-3 py-2.5 font-mono text-sm text-ink focus:border-accent"
          />
        </div>

        <div className="sm:col-span-3">
          <button
            type="button"
            onClick={agregarItem}
            disabled={deshabilitado || !productoSeleccionado}
            className="inline-flex w-full items-center justify-center gap-1.5 border border-accent bg-canvas px-3 py-2.5 text-xs font-semibold uppercase tracking-wider text-accent transition-colors hover:bg-accent hover:text-accent-ink disabled:cursor-not-allowed disabled:opacity-40"
          >
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            Agregar
          </button>
        </div>
      </div>

      {items.length === 0 ? (
        <p className="border border-dashed border-border px-4 py-4 text-xs text-ink-muted">
          Agregá al menos un producto para calcular el total del pedido.
        </p>
      ) : (
        <ul className="divide-y divide-border border border-border bg-canvas">
          {items.map((item) => {
            const prod = productosPorId.get(item.productoId);
            const precio = prod ? Number(prod.precio_venta) : 0;
            const cant = esNumeroDecimalValido(item.cantidad)
              ? Number(normalizarDecimalEntrada(item.cantidad))
              : 0;
            const subtotal = precio * cant;

            return (
              <li
                key={item.productoId}
                className="flex flex-col gap-3 p-3.5 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="min-w-0">
                  <p className="truncate text-sm font-medium text-ink">
                    {prod?.nombre ?? `Producto #${item.productoId}`}
                  </p>
                  <p className="swiss-num font-mono text-[11px] text-ink-muted">
                    Unitario: {formatearMoneda(precio)}
                  </p>
                </div>

                <div className="flex items-center gap-3">
                  <input
                    type="text"
                    inputMode="decimal"
                    aria-label={`Cantidad para ${prod?.nombre ?? "producto"}`}
                    value={item.cantidad}
                    onChange={(event) => actualizarCantidad(item.productoId, event.target.value)}
                    disabled={deshabilitado}
                    className="swiss-num w-20 border border-border bg-surface px-2.5 py-1.5 text-right font-mono text-sm text-ink focus:border-accent"
                  />
                  <span className="swiss-num w-28 text-right font-mono text-sm font-semibold text-ink">
                    {formatearMoneda(subtotal)}
                  </span>
                  <button
                    type="button"
                    onClick={() => quitarItem(item.productoId)}
                    disabled={deshabilitado}
                    aria-label={`Quitar ${prod?.nombre ?? "producto"}`}
                    className="p-1 text-ink-muted hover:text-accent"
                  >
                    <Trash2 className="h-4 w-4" aria-hidden="true" />
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      )}

      <div className="flex items-center justify-between border-t border-border pt-3">
        <span className="swiss-kicker">Total estimado · TICKET_X (IVA $0,00)</span>
        <span className="swiss-num font-mono text-lg font-semibold text-accent">
          {formatearMoneda(totalEstimado)}
        </span>
      </div>
    </div>
  );
}
