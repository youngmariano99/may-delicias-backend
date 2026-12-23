"use client";

import Link from "next/link";
import { Eye, MessageSquare } from "lucide-react";
import {
  ETIQUETAS_ESTADO_PAGO,
  ETIQUETAS_ESTADO_PEDIDO,
  formatearFechaHora,
  resolverNombreCliente,
  type Cliente,
  type EstadoPago,
  type EstadoPedido,
  type Venta,
} from "@/lib/pedidos-api";
import { formatearMoneda } from "@/lib/productos-api";

interface PedidosListaViewProps {
  ventas: readonly Venta[];
  clientesPorId: Map<number, Cliente>;
  actualizandoId: number | null;
  onCambiarEstado: (
    ventaId: number,
    cambio: { estado_pedido?: EstadoPedido; estado_pago?: EstadoPago }
  ) => void;
  onAbrirWhatsapp: (ventaId: number, clienteNombre: string) => void;
}

/**
 * Render responsive de pedidos: tarjetas apiladas en móvil (375px) y tabla suiza en escritorio.
 */
export function PedidosListaView({
  ventas,
  clientesPorId,
  actualizandoId,
  onCambiarEstado,
  onAbrirWhatsapp,
}: PedidosListaViewProps) {
  return (
    <>
      <ul className="space-y-3 md:hidden">
        {ventas.map((venta) => {
          const clienteNombre = resolverNombreCliente(venta, clientesPorId);
          const ocupado = actualizandoId === venta.id;
          return (
            <li key={venta.id} className="space-y-3 border border-border bg-surface p-4">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
                    #{venta.id} · {venta.tipo_comprobante} · {formatearFechaHora(venta.creado_en)}
                  </p>
                  <h2 className="mt-0.5 truncate text-base font-semibold text-ink">
                    {clienteNombre}
                  </h2>
                </div>
                <p className="swiss-num shrink-0 font-mono text-sm font-semibold text-ink">
                  {formatearMoneda(venta.total)}
                </p>
              </div>

              <div className="flex flex-wrap gap-2 font-mono text-[11px] uppercase tracking-wider">
                <span
                  className={`border px-2 py-0.5 ${
                    venta.estado_pedido === "PENDIENTE"
                      ? "border-accent text-accent"
                      : "border-border-strong text-ink-secondary"
                  }`}
                >
                  {ETIQUETAS_ESTADO_PEDIDO[venta.estado_pedido]}
                </span>
                <span className="border border-border-strong px-2 py-0.5 text-ink-secondary">
                  Pago: {ETIQUETAS_ESTADO_PAGO[venta.estado_pago]}
                </span>
              </div>

              <div className="flex flex-wrap gap-2 border-t border-border pt-3">
                {venta.estado_pedido === "PENDIENTE" ? (
                  <button
                    type="button"
                    disabled={ocupado}
                    onClick={() => onCambiarEstado(venta.id, { estado_pedido: "ENTREGADO" })}
                    className="border border-border-strong bg-canvas px-2.5 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-ink hover:border-accent hover:text-accent disabled:opacity-50"
                  >
                    Entregar
                  </button>
                ) : null}
                {venta.estado_pago !== "PAGADO" && venta.estado_pedido !== "CANCELADO" ? (
                  <button
                    type="button"
                    disabled={ocupado}
                    onClick={() => onCambiarEstado(venta.id, { estado_pago: "PAGADO" })}
                    className="border border-border-strong bg-canvas px-2.5 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-ink hover:border-accent hover:text-accent disabled:opacity-50"
                  >
                    Pagado
                  </button>
                ) : null}
                <button
                  type="button"
                  onClick={() => onAbrirWhatsapp(venta.id, clienteNombre)}
                  className="inline-flex items-center gap-1 border border-accent bg-canvas px-2.5 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-accent hover:bg-accent hover:text-accent-ink"
                >
                  <MessageSquare className="h-3.5 w-3.5" aria-hidden="true" />
                  WhatsApp
                </button>
                <Link
                  href={`/pedidos/${venta.id}`}
                  className="ml-auto inline-flex items-center gap-1 border border-border px-2.5 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-ink-secondary hover:text-ink"
                >
                  <Eye className="h-3.5 w-3.5" aria-hidden="true" />
                  Detalle
                </Link>
              </div>
            </li>
          );
        })}
      </ul>

      <div className="hidden overflow-x-auto border border-border bg-surface md:block">
        <table className="w-full border-collapse text-left text-sm">
          <thead>
            <tr className="border-b border-border bg-canvas font-mono text-[11px] uppercase tracking-wider text-ink-muted">
              <th className="px-4 py-3 font-semibold">Pedido</th>
              <th className="px-4 py-3 font-semibold">Cliente</th>
              <th className="px-4 py-3 font-semibold">Estado</th>
              <th className="px-4 py-3 font-semibold">Pago</th>
              <th className="px-4 py-3 text-right font-semibold">Total</th>
              <th className="px-4 py-3 text-right font-semibold">Acciones</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {ventas.map((venta) => {
              const clienteNombre = resolverNombreCliente(venta, clientesPorId);
              const ocupado = actualizandoId === venta.id;
              return (
                <tr key={venta.id} className="transition-colors hover:bg-surface-hover">
                  <td className="px-4 py-3">
                    <p className="font-mono text-xs font-semibold text-ink">#{venta.id}</p>
                    <p className="font-mono text-[11px] text-ink-muted">
                      {formatearFechaHora(venta.creado_en)}
                    </p>
                  </td>
                  <td className="px-4 py-3">
                    <p className="font-medium text-ink">{clienteNombre}</p>
                    <p className="font-mono text-[11px] text-ink-muted">
                      {venta.items.length} ítem(s) · {venta.canal_origen}
                    </p>
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-block border px-2 py-0.5 font-mono text-[11px] uppercase tracking-wider ${
                        venta.estado_pedido === "PENDIENTE"
                          ? "border-accent text-accent"
                          : "border-border-strong text-ink-secondary"
                      }`}
                    >
                      {ETIQUETAS_ESTADO_PEDIDO[venta.estado_pedido]}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <span className="font-mono text-xs text-ink-secondary">
                      {ETIQUETAS_ESTADO_PAGO[venta.estado_pago]}
                    </span>
                  </td>
                  <td className="swiss-num px-4 py-3 text-right font-mono font-semibold text-ink">
                    {formatearMoneda(venta.total)}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center justify-end gap-1.5">
                      {venta.estado_pedido === "PENDIENTE" ? (
                        <button
                          type="button"
                          disabled={ocupado}
                          onClick={() => onCambiarEstado(venta.id, { estado_pedido: "ENTREGADO" })}
                          className="border border-border-strong bg-canvas px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wider text-ink hover:border-accent hover:text-accent disabled:opacity-50"
                        >
                          Entregar
                        </button>
                      ) : null}
                      {venta.estado_pago !== "PAGADO" && venta.estado_pedido !== "CANCELADO" ? (
                        <button
                          type="button"
                          disabled={ocupado}
                          onClick={() => onCambiarEstado(venta.id, { estado_pago: "PAGADO" })}
                          className="border border-border-strong bg-canvas px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wider text-ink hover:border-accent hover:text-accent disabled:opacity-50"
                        >
                          Pagado
                        </button>
                      ) : null}
                      <button
                        type="button"
                        onClick={() => onAbrirWhatsapp(venta.id, clienteNombre)}
                        aria-label={`Enviar WhatsApp para pedido #${venta.id}`}
                        className="inline-flex items-center gap-1 border border-accent bg-canvas px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wider text-accent hover:bg-accent hover:text-accent-ink"
                      >
                        <MessageSquare className="h-3.5 w-3.5" aria-hidden="true" />
                        WA
                      </button>
                      <Link
                        href={`/pedidos/${venta.id}`}
                        className="border border-border px-2.5 py-1 text-[11px] font-semibold uppercase tracking-wider text-ink-secondary hover:text-ink"
                      >
                        Detalle
                      </Link>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </>
  );
}
