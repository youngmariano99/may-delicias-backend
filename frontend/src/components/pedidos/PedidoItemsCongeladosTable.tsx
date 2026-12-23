import { Lock } from "lucide-react";
import type { VentaItem } from "@/lib/pedidos-api";
import { formatearMoneda, type Producto } from "@/lib/productos-api";

interface PedidoItemsCongeladosTableProps {
  items: readonly VentaItem[];
  productosPorId: Map<number, Producto>;
}

/**
 * Tabla inmutable de ítems con precio_unitario y costo_unitario congelados históricamente.
 */
export function PedidoItemsCongeladosTable({
  items,
  productosPorId,
}: PedidoItemsCongeladosTableProps) {
  return (
    <section className="space-y-4 border border-border bg-surface p-5 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border pb-4">
        <div>
          <p className="swiss-kicker">Detalle histórico inmutable</p>
          <h3 className="mt-1 text-base font-semibold text-ink">
            Ítems con Precio y Costo Congelados
          </h3>
        </div>
        <span className="inline-flex items-center gap-1.5 border border-border-strong bg-canvas px-2.5 py-1 font-mono text-[11px] text-ink-secondary">
          <Lock className="h-3 w-3 text-accent" aria-hidden="true" />
          Congelado al confirmar
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-sm">
          <thead>
            <tr className="border-b border-border font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              <th className="py-2.5 pr-4">Producto</th>
              <th className="px-3 py-2.5 text-right">Cant.</th>
              <th className="px-3 py-2.5 text-right">Precio unit.</th>
              <th className="px-3 py-2.5 text-right">Costo unit.</th>
              <th className="pl-3 py-2.5 text-right">Subtotal</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {items.map((item) => {
              const prod = productosPorId.get(item.producto_id);
              const subtotal = Number(item.precio_unitario) * Number(item.cantidad);
              return (
                <tr key={item.id}>
                  <td className="py-3 pr-4">
                    <p className="font-medium text-ink">
                      {prod?.nombre ?? `Producto #${item.producto_id}`}
                    </p>
                    {prod ? (
                      <p className="font-mono text-[11px] text-ink-muted">{prod.sku}</p>
                    ) : null}
                  </td>
                  <td className="swiss-num px-3 py-3 text-right font-mono text-ink">
                    {Number(item.cantidad)}
                  </td>
                  <td className="swiss-num px-3 py-3 text-right font-mono text-ink">
                    {formatearMoneda(item.precio_unitario)}
                  </td>
                  <td className="swiss-num px-3 py-3 text-right font-mono text-ink-secondary">
                    {formatearMoneda(item.costo_unitario)}
                  </td>
                  <td className="swiss-num pl-3 py-3 text-right font-mono font-semibold text-ink">
                    {formatearMoneda(subtotal)}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
