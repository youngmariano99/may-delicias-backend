"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { MessageSquare } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { NotaCreditoForm } from "@/components/pedidos/NotaCreditoForm";
import { PedidoItemsCongeladosTable } from "@/components/pedidos/PedidoItemsCongeladosTable";
import { WhatsappModal } from "@/components/pedidos/WhatsappModal";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import { CATALOGO_ERRORES_MD } from "@/lib/errors";
import {
  actualizarEstadoVenta,
  ETIQUETAS_ESTADO_PAGO,
  ETIQUETAS_ESTADO_PEDIDO,
  ETIQUETAS_MEDIO_PAGO,
  formatearFechaHora,
  listarClientes,
  listarNotasCreditoPorVenta,
  listarPlantillasWhatsapp,
  obtenerVenta,
  resolverNombreCliente,
  type Cliente,
  type EstadoPago,
  type EstadoPedido,
  type MedioPago,
  type NotaCredito,
  type PlantillaWhatsapp,
  type Venta,
} from "@/lib/pedidos-api";
import { formatearMoneda, listarProductos, type Producto } from "@/lib/productos-api";

export function PedidoDetalleView() {
  const params = useParams<{ id: string }>();
  const ventaId = Number(params.id);
  const idValido = Number.isInteger(ventaId) && ventaId > 0;

  const [venta, setVenta] = useState<Venta | null>(null);
  const [notas, setNotas] = useState<NotaCredito[]>([]);
  const [productos, setProductos] = useState<Producto[]>([]);
  const [clientes, setClientes] = useState<Cliente[]>([]);
  const [plantillas, setPlantillas] = useState<PlantillaWhatsapp[]>([]);
  const [cargando, setCargando] = useState(idValido);
  const [error, setError] = useState<ErrorAmigable | null>(
    idValido
      ? null
      : { codigo: "MD-CORE-004", mensaje: CATALOGO_ERRORES_MD["MD-CORE-004"], requestId: null }
  );
  const [actualizandoEstado, setActualizandoEstado] = useState(false);
  const [abiertoWhatsapp, setAbiertoWhatsapp] = useState(false);

  useEffect(() => {
    if (!idValido) return;

    let activo = true;
    const controller = new AbortController();

    Promise.all([
      obtenerVenta(ventaId, controller.signal),
      listarNotasCreditoPorVenta(ventaId, controller.signal),
      listarProductos(undefined, controller.signal),
      listarClientes(controller.signal),
      listarPlantillasWhatsapp(controller.signal),
    ])
      .then(([v, n, p, c, pl]) => {
        if (!activo || controller.signal.aborted) return;
        setVenta(v);
        setNotas(n);
        setProductos(p);
        setClientes(c);
        setPlantillas(pl);
        setError(null);
      })
      .catch((err) => {
        if (!activo || controller.signal.aborted) return;
        setError(normalizarErrorCliente(err));
      })
      .finally(() => {
        if (activo && !controller.signal.aborted) {
          setCargando(false);
        }
      });

    return () => {
      activo = false;
      controller.abort();
    };
  }, [idValido, ventaId]);

  async function actualizarEstado(cambio: {
    estado_pedido?: EstadoPedido;
    estado_pago?: EstadoPago;
    medio_pago?: MedioPago | null;
  }) {
    if (!venta) return;
    setActualizandoEstado(true);
    setError(null);
    try {
      const actualizada = await actualizarEstadoVenta(venta.id, cambio);
      setVenta(actualizada);
    } catch (err) {
      setError(normalizarErrorCliente(err));
    } finally {
      setActualizandoEstado(false);
    }
  }

  if (cargando) {
    return (
      <p className="border border-border bg-surface p-6 text-sm text-ink-secondary">
        Cargando detalle del pedido...
      </p>
    );
  }

  if (!venta) {
    return error ? <ErrorBanner error={error} /> : null;
  }

  const productosPorId = new Map(productos.map((p) => [p.id, p]));
  const clientesPorId = new Map(clientes.map((c) => [c.id, c]));
  const clienteNombre = resolverNombreCliente(venta, clientesPorId);

  const totalVenta = Number(venta.total);
  const totalAnulado = notas.reduce((acc, nc) => acc + Number(nc.monto), 0);
  const saldoDisponible = Math.max(0, Number((totalVenta - totalAnulado).toFixed(2)));
  const costoCongeladoTotal = venta.items.reduce(
    (acc, item) => acc + Number(item.costo_unitario) * Number(item.cantidad),
    0
  );

  return (
    <div className="space-y-6">
      {error ? <ErrorBanner error={error} onDismiss={() => setError(null)} /> : null}

      <section className="space-y-5 border border-border bg-surface p-5 sm:p-6">
        <div className="flex flex-col gap-4 border-b border-border pb-4 sm:flex-row sm:items-start sm:justify-between">
          <div className="space-y-1">
            <p className="swiss-kicker">
              Pedido #{venta.id} · {venta.tipo_comprobante} · {venta.canal_origen}
            </p>
            <h2 className="text-xl font-semibold text-ink">{clienteNombre}</h2>
            <p className="font-mono text-xs text-ink-muted">
              Creado: {formatearFechaHora(venta.creado_en)}
              {venta.fecha_entrega ? ` · Entrega: ${formatearFechaHora(venta.fecha_entrega)}` : ""}
            </p>
          </div>

          <button
            type="button"
            onClick={() => setAbiertoWhatsapp(true)}
            className="inline-flex items-center justify-center gap-2 border border-accent bg-canvas px-4 py-2 text-xs font-semibold uppercase tracking-wider text-accent hover:bg-accent hover:text-accent-ink"
          >
            <MessageSquare className="h-3.5 w-3.5" aria-hidden="true" />
            Mensaje WhatsApp
          </button>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="space-y-1.5">
            <label htmlFor="detalle-estado-pedido" className="swiss-kicker block">
              Estado del pedido
            </label>
            <select
              id="detalle-estado-pedido"
              value={venta.estado_pedido}
              disabled={actualizandoEstado}
              onChange={(event) =>
                void actualizarEstado({ estado_pedido: event.target.value as EstadoPedido })
              }
              className="w-full border border-border-strong bg-canvas px-3 py-2 text-sm text-ink focus:border-accent"
            >
              {(["PENDIENTE", "ENTREGADO", "CANCELADO"] as const).map((st) => (
                <option key={st} value={st}>
                  {ETIQUETAS_ESTADO_PEDIDO[st]}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="detalle-estado-pago" className="swiss-kicker block">
              Estado de pago
            </label>
            <select
              id="detalle-estado-pago"
              value={venta.estado_pago}
              disabled={actualizandoEstado}
              onChange={(event) =>
                void actualizarEstado({ estado_pago: event.target.value as EstadoPago })
              }
              className="w-full border border-border-strong bg-canvas px-3 py-2 text-sm text-ink focus:border-accent"
            >
              {(["PENDIENTE", "SENA", "PAGADO"] as const).map((st) => (
                <option key={st} value={st}>
                  {ETIQUETAS_ESTADO_PAGO[st]}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="detalle-medio-pago" className="swiss-kicker block">
              Medio de pago
            </label>
            <select
              id="detalle-medio-pago"
              value={venta.medio_pago ?? ""}
              disabled={actualizandoEstado}
              onChange={(event) =>
                void actualizarEstado({
                  medio_pago: (event.target.value || null) as MedioPago | null,
                })
              }
              className="w-full border border-border-strong bg-canvas px-3 py-2 text-sm text-ink focus:border-accent"
            >
              <option value="">Sin especificar</option>
              {(["EFECTIVO", "MERCADO_PAGO", "CUENTA_DNI", "TRANSFERENCIA"] as const).map((mp) => (
                <option key={mp} value={mp}>
                  {ETIQUETAS_MEDIO_PAGO[mp]}
                </option>
              ))}
            </select>
          </div>
        </div>

        <dl className="grid grid-cols-2 gap-3 border-t border-border pt-4 lg:grid-cols-4">
          <div className="border border-border bg-canvas p-3">
            <dt className="swiss-kicker">Total venta</dt>
            <dd className="swiss-num mt-1 font-mono text-base font-semibold text-ink">
              {formatearMoneda(venta.total)}
            </dd>
          </div>
          <div className="border border-border bg-canvas p-3">
            <dt className="swiss-kicker">Costo congelado</dt>
            <dd className="swiss-num mt-1 font-mono text-base text-ink-secondary">
              {formatearMoneda(costoCongeladoTotal)}
            </dd>
          </div>
          <div className="border border-border bg-canvas p-3">
            <dt className="swiss-kicker">Anulado (NC)</dt>
            <dd className="swiss-num mt-1 font-mono text-base text-accent">
              {formatearMoneda(totalAnulado)}
            </dd>
          </div>
          <div className="border border-border bg-canvas p-3">
            <dt className="swiss-kicker">Neto vigente</dt>
            <dd className="swiss-num mt-1 font-mono text-base font-semibold text-ink">
              {formatearMoneda(saldoDisponible)}
            </dd>
          </div>
        </dl>
      </section>

      <PedidoItemsCongeladosTable items={venta.items} productosPorId={productosPorId} />

      <NotaCreditoForm
        ventaId={venta.id}
        saldoDisponible={saldoDisponible}
        notasExistentes={notas}
        onNotaEmitida={(nueva) => setNotas((prev) => [nueva, ...prev])}
      />

      {abiertoWhatsapp ? (
        <WhatsappModal
          ventaId={venta.id}
          clienteNombre={clienteNombre}
          plantillas={plantillas}
          onClose={() => setAbiertoWhatsapp(false)}
        />
      ) : null}
    </div>
  );
}
