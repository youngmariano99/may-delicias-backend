"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Check, Plus, RefreshCw } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { PedidosListaView } from "@/components/pedidos/PedidosListaView";
import { WhatsappModal } from "@/components/pedidos/WhatsappModal";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import {
  actualizarEstadoVenta,
  listarClientes,
  listarPlantillasWhatsapp,
  listarVentas,
  type Cliente,
  type EstadoPago,
  type EstadoPedido,
  type PlantillaWhatsapp,
  type Venta,
} from "@/lib/pedidos-api";

export function PedidosCuaderno() {
  const searchParams = useSearchParams();
  const pedidoCreadoId = searchParams.get("creado");

  const [ventas, setVentas] = useState<Venta[]>([]);
  const [clientes, setClientes] = useState<Cliente[]>([]);
  const [plantillas, setPlantillas] = useState<PlantillaWhatsapp[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<ErrorAmigable | null>(null);

  const [filtroPedido, setFiltroPedido] = useState<EstadoPedido | "">("");
  const [filtroPago, setFiltroPago] = useState<EstadoPago | "">("");
  const [actualizandoId, setActualizandoId] = useState<number | null>(null);
  const [modalWhatsapp, setModalWhatsapp] = useState<{
    ventaId: number;
    clienteNombre: string;
  } | null>(null);

  const cargarTodo = useCallback(
    async (signal?: AbortSignal) => {
      const [listaVentas, listaClientes, listaPlantillas] = await Promise.all([
        listarVentas(
          { estado_pedido: filtroPedido, estado_pago: filtroPago, limit: 100 },
          signal
        ),
        listarClientes(signal),
        listarPlantillasWhatsapp(signal),
      ]);
      return { listaVentas, listaClientes, listaPlantillas };
    },
    [filtroPedido, filtroPago]
  );

  useEffect(() => {
    let activo = true;
    const controller = new AbortController();

    cargarTodo(controller.signal)
      .then(({ listaVentas, listaClientes, listaPlantillas }) => {
        if (!activo || controller.signal.aborted) return;
        setVentas(listaVentas);
        setClientes(listaClientes);
        setPlantillas(listaPlantillas);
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
  }, [cargarTodo]);

  async function recargarManual() {
    setCargando(true);
    setError(null);
    try {
      const datos = await cargarTodo();
      setVentas(datos.listaVentas);
      setClientes(datos.listaClientes);
      setPlantillas(datos.listaPlantillas);
    } catch (err) {
      setError(normalizarErrorCliente(err));
    } finally {
      setCargando(false);
    }
  }

  async function cambiarEstadoRapido(
    ventaId: number,
    cambio: { estado_pedido?: EstadoPedido; estado_pago?: EstadoPago }
  ) {
    setActualizandoId(ventaId);
    setError(null);
    try {
      const actualizada = await actualizarEstadoVenta(ventaId, cambio);
      setVentas((prev) => prev.map((v) => (v.id === ventaId ? actualizada : v)));
    } catch (err) {
      setError(normalizarErrorCliente(err));
    } finally {
      setActualizandoId(null);
    }
  }

  const clientesPorId = new Map(clientes.map((c) => [c.id, c]));

  return (
    <div className="space-y-6">
      {pedidoCreadoId ? (
        <div
          role="status"
          className="flex items-center justify-between gap-3 border border-border-strong bg-surface px-4 py-3 text-sm text-ink"
        >
          <span className="flex items-center gap-2">
            <Check className="h-4 w-4 shrink-0 text-accent" aria-hidden="true" />
            Pedido <strong className="font-mono text-accent">#{pedidoCreadoId}</strong> registrado
            correctamente.
          </span>
          <Link
            href={`/pedidos/${pedidoCreadoId}`}
            className="font-mono text-xs uppercase tracking-wider text-accent hover:text-accent-hover"
          >
            Ver detalle
          </Link>
        </div>
      ) : null}

      {error ? <ErrorBanner error={error} onRetry={() => void recargarManual()} /> : null}

      <div className="grid grid-cols-1 gap-3 border border-border bg-surface p-4 sm:grid-cols-12">
        <div className="sm:col-span-5">
          <label htmlFor="filtro-estado-pedido" className="sr-only">
            Filtrar por estado del pedido
          </label>
          <select
            id="filtro-estado-pedido"
            value={filtroPedido}
            onChange={(event) => {
              setCargando(true);
              setFiltroPedido(event.target.value as EstadoPedido | "");
            }}
            className="w-full border border-border-strong bg-canvas px-3 py-2 text-sm text-ink focus:border-accent"
          >
            <option value="">Estado pedido: Todos</option>
            <option value="PENDIENTE">Pedido: Pendiente</option>
            <option value="ENTREGADO">Pedido: Entregado</option>
            <option value="CANCELADO">Pedido: Cancelado</option>
          </select>
        </div>

        <div className="sm:col-span-5">
          <label htmlFor="filtro-estado-pago" className="sr-only">
            Filtrar por estado de pago
          </label>
          <select
            id="filtro-estado-pago"
            value={filtroPago}
            onChange={(event) => {
              setCargando(true);
              setFiltroPago(event.target.value as EstadoPago | "");
            }}
            className="w-full border border-border-strong bg-canvas px-3 py-2 text-sm text-ink focus:border-accent"
          >
            <option value="">Estado pago: Todos</option>
            <option value="PENDIENTE">Pago: Pendiente</option>
            <option value="SENA">Pago: Seña</option>
            <option value="PAGADO">Pago: Pagado</option>
          </select>
        </div>

        <div className="sm:col-span-2">
          <button
            type="button"
            onClick={() => void recargarManual()}
            disabled={cargando}
            className="inline-flex w-full items-center justify-center gap-1.5 border border-border-strong bg-canvas px-3 py-2 text-xs font-semibold uppercase tracking-wider text-ink-secondary hover:bg-surface-hover hover:text-ink disabled:opacity-60"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${cargando ? "animate-spin" : ""}`} aria-hidden="true" />
            Actualizar
          </button>
        </div>
      </div>

      {cargando ? (
        <p className="border border-border bg-surface p-6 text-sm text-ink-secondary">
          Cargando cuaderno de pedidos...
        </p>
      ) : ventas.length === 0 ? (
        <div className="space-y-4 border border-border bg-surface p-6 text-center">
          <p className="text-sm text-ink-secondary">
            No hay pedidos registrados para los filtros seleccionados.
          </p>
          <Link
            href="/pedidos/nuevo"
            className="inline-flex items-center gap-2 bg-accent px-4 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink hover:bg-accent-hover"
          >
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            Cargar primer pedido
          </Link>
        </div>
      ) : (
        <PedidosListaView
          ventas={ventas}
          clientesPorId={clientesPorId}
          actualizandoId={actualizandoId}
          onCambiarEstado={(id, cambio) => void cambiarEstadoRapido(id, cambio)}
          onAbrirWhatsapp={(ventaId, clienteNombre) =>
            setModalWhatsapp({ ventaId, clienteNombre })
          }
        />
      )}

      {modalWhatsapp ? (
        <WhatsappModal
          ventaId={modalWhatsapp.ventaId}
          clienteNombre={modalWhatsapp.clienteNombre}
          plantillas={plantillas}
          onClose={() => setModalWhatsapp(null)}
        />
      ) : null}
    </div>
  );
}
