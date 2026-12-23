"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { ArrowLeft, ArrowRight, Save } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { NuevoPedidoClienteStep } from "@/components/pedidos/NuevoPedidoClienteStep";
import {
  NuevoPedidoItemsStep,
  type PedidoItemDraft,
} from "@/components/pedidos/NuevoPedidoItemsStep";
import { NuevoPedidoPagoStep } from "@/components/pedidos/NuevoPedidoPagoStep";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import { CATALOGO_ERRORES_MD } from "@/lib/errors";
import {
  crearVenta,
  generarClaveIdempotencia,
  listarClientes,
  type CanalOrigen,
  type Cliente,
  type EstadoPago,
  type MedioPago,
} from "@/lib/pedidos-api";
import {
  esNumeroDecimalValido,
  listarProductos,
  normalizarDecimalEntrada,
  type Producto,
} from "@/lib/productos-api";

type PasoNumero = 1 | 2 | 3;

const PASOS: readonly { id: PasoNumero; titulo: string }[] = [
  { id: 1, titulo: "01 · Cliente" },
  { id: 2, titulo: "02 · Ítems" },
  { id: 3, titulo: "03 · Pago y Confirmar" },
];

/**
 * Carga rápida de pedido en 3 pasos con clave_idempotencia UUID estable
 * para impedir duplicaciones por doble clic o reintentos de red.
 */
export function NuevoPedidoForm() {
  const router = useRouter();

  const [claveIdempotencia] = useState<string>(() => generarClaveIdempotencia());
  const enviandoRef = useRef(false);

  const [paso, setPaso] = useState<PasoNumero>(1);
  const [clientes, setClientes] = useState<Cliente[]>([]);
  const [productos, setProductos] = useState<Producto[]>([]);
  const [cargandoCatalogos, setCargandoCatalogos] = useState(true);
  const [error, setError] = useState<ErrorAmigable | null>(null);
  const [guardando, setGuardando] = useState(false);

  const [tipoCliente, setTipoCliente] = useState<"registrado" | "ocasional">("registrado");
  const [clienteId, setClienteId] = useState("");
  const [clienteOcasional, setClienteOcasional] = useState("");
  const [canalOrigen, setCanalOrigen] = useState<CanalOrigen>("WHATSAPP");
  const [fechaEntrega, setFechaEntrega] = useState("");
  const [observaciones, setObservaciones] = useState("");

  const [items, setItems] = useState<PedidoItemDraft[]>([]);

  const [estadoPago, setEstadoPago] = useState<EstadoPago>("PENDIENTE");
  const [medioPago, setMedioPago] = useState<MedioPago | "">("");
  const [montoSena, setMontoSena] = useState("0");

  useEffect(() => {
    let activo = true;
    const controller = new AbortController();

    Promise.all([listarClientes(controller.signal), listarProductos(undefined, controller.signal)])
      .then(([listaClientes, listaProductos]) => {
        if (!activo || controller.signal.aborted) return;
        setClientes(listaClientes);
        setProductos(listaProductos);
      })
      .catch((err) => {
        if (!activo || controller.signal.aborted) return;
        setError(normalizarErrorCliente(err));
      })
      .finally(() => {
        if (activo && !controller.signal.aborted) {
          setCargandoCatalogos(false);
        }
      });

    return () => {
      activo = false;
      controller.abort();
    };
  }, []);

  const productosPorId = new Map(productos.map((p) => [p.id, p]));
  const totalEstimado = items.reduce((acum, item) => {
    const prod = productosPorId.get(item.productoId);
    if (!prod || !esNumeroDecimalValido(item.cantidad)) return acum;
    return acum + Number(prod.precio_venta) * Number(normalizarDecimalEntrada(item.cantidad));
  }, 0);

  function avanzarPaso(siguiente: PasoNumero) {
    setError(null);
    if (siguiente === 3 && items.length === 0) {
      setError({
        codigo: "MD-VENT-002",
        mensaje: CATALOGO_ERRORES_MD["MD-VENT-002"],
        requestId: null,
      });
      return;
    }
    setPaso(siguiente);
  }

  async function manejarSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (enviandoRef.current) return;
    setError(null);

    if (items.length === 0) {
      setError({ codigo: "MD-VENT-002", mensaje: CATALOGO_ERRORES_MD["MD-VENT-002"], requestId: null });
      setPaso(2);
      return;
    }

    const itemsPayload = [];
    for (const item of items) {
      if (
        !esNumeroDecimalValido(item.cantidad) ||
        Number(normalizarDecimalEntrada(item.cantidad)) <= 0
      ) {
        setError({ codigo: "MD-VENT-002", mensaje: CATALOGO_ERRORES_MD["MD-VENT-002"], requestId: null });
        setPaso(2);
        return;
      }
      itemsPayload.push({
        producto_id: item.productoId,
        cantidad: normalizarDecimalEntrada(item.cantidad),
      });
    }

    const senaNorm = montoSena.trim() === "" ? "0" : normalizarDecimalEntrada(montoSena);
    if (!esNumeroDecimalValido(senaNorm)) {
      setError({ codigo: "MD-CORE-001", mensaje: CATALOGO_ERRORES_MD["MD-CORE-001"], requestId: null });
      return;
    }
    if (Number(senaNorm) > totalEstimado) {
      setError({ codigo: "MD-VENT-004", mensaje: CATALOGO_ERRORES_MD["MD-VENT-004"], requestId: null });
      return;
    }

    enviandoRef.current = true;
    setGuardando(true);

    try {
      const creada = await crearVenta({
        clave_idempotencia: claveIdempotencia,
        cliente_id: tipoCliente === "registrado" && clienteId ? Number(clienteId) : null,
        cliente_ocasional_nombre:
          tipoCliente === "ocasional" && clienteOcasional.trim()
            ? clienteOcasional.trim()
            : null,
        canal_origen: canalOrigen,
        fecha_entrega: fechaEntrega ? new Date(fechaEntrega).toISOString() : null,
        estado_pedido: "PENDIENTE",
        estado_pago: estadoPago,
        medio_pago: medioPago || null,
        monto_sena:
          estadoPago === "SENA"
            ? senaNorm
            : estadoPago === "PAGADO"
              ? totalEstimado.toFixed(2)
              : "0",
        tipo_comprobante: "TICKET_X",
        observaciones: observaciones.trim() || null,
        items: itemsPayload,
      });

      router.push(`/pedidos?creado=${creada.id}`);
    } catch (err) {
      setError(normalizarErrorCliente(err));
      enviandoRef.current = false;
      setGuardando(false);
    }
  }

  return (
    <form onSubmit={(event) => void manejarSubmit(event)} noValidate className="space-y-6">
      <nav aria-label="Pasos de carga de pedido" className="grid grid-cols-3 gap-2">
        {PASOS.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => avanzarPaso(item.id)}
            disabled={guardando}
            className={`border px-3 py-2.5 text-left font-mono text-xs font-semibold uppercase tracking-wider transition-colors ${
              paso === item.id
                ? "border-accent bg-accent-muted text-ink"
                : "border-border bg-surface text-ink-muted hover:border-border-strong hover:text-ink"
            }`}
          >
            {item.titulo}
          </button>
        ))}
      </nav>

      {error ? <ErrorBanner error={error} onDismiss={() => setError(null)} /> : null}

      {paso === 1 ? (
        <NuevoPedidoClienteStep
          tipoCliente={tipoCliente}
          onCambiarTipoCliente={setTipoCliente}
          clientes={clientes}
          cargandoClientes={cargandoCatalogos}
          clienteId={clienteId}
          onCambiarClienteId={setClienteId}
          clienteOcasional={clienteOcasional}
          onCambiarClienteOcasional={setClienteOcasional}
          canalOrigen={canalOrigen}
          onCambiarCanal={setCanalOrigen}
          fechaEntrega={fechaEntrega}
          onCambiarFechaEntrega={setFechaEntrega}
          observaciones={observaciones}
          onCambiarObservaciones={setObservaciones}
        />
      ) : null}

      {paso === 2 ? (
        <section className="space-y-5 border border-border bg-surface p-5 sm:p-6">
          <div className="space-y-1 border-b border-border pb-4">
            <p className="swiss-kicker">Paso 2 de 3</p>
            <h2 className="text-base font-semibold text-ink">Productos del Pedido</h2>
          </div>
          <NuevoPedidoItemsStep
            productos={productos}
            cargandoProductos={cargandoCatalogos}
            items={items}
            onCambiarItems={setItems}
            deshabilitado={guardando}
          />
        </section>
      ) : null}

      {paso === 3 ? (
        <NuevoPedidoPagoStep
          estadoPago={estadoPago}
          onCambiarEstadoPago={setEstadoPago}
          medioPago={medioPago}
          onCambiarMedioPago={setMedioPago}
          montoSena={montoSena}
          onCambiarMontoSena={setMontoSena}
          cantidadItems={items.length}
          totalEstimado={totalEstimado}
          claveIdempotencia={claveIdempotencia}
          deshabilitado={guardando}
        />
      ) : null}

      <div className="flex flex-col-reverse gap-3 border-t border-border pt-5 sm:flex-row sm:items-center sm:justify-between">
        {paso === 1 ? (
          <Link
            href="/pedidos"
            className="inline-flex items-center justify-center border border-border-strong bg-surface px-4 py-2.5 text-xs font-semibold uppercase tracking-wider text-ink-secondary hover:text-ink"
          >
            Cancelar
          </Link>
        ) : (
          <button
            type="button"
            disabled={guardando}
            onClick={() => setPaso((paso - 1) as PasoNumero)}
            className="inline-flex items-center justify-center gap-1.5 border border-border-strong bg-surface px-4 py-2.5 text-xs font-semibold uppercase tracking-wider text-ink-secondary hover:text-ink"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Paso anterior
          </button>
        )}

        {paso < 3 ? (
          <button
            type="button"
            onClick={() => avanzarPaso((paso + 1) as PasoNumero)}
            className="inline-flex items-center justify-center gap-2 bg-accent px-6 py-2.5 text-xs font-semibold uppercase tracking-wider text-accent-ink hover:bg-accent-hover"
          >
            Siguiente paso
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </button>
        ) : (
          <button
            type="submit"
            disabled={guardando}
            className="inline-flex items-center justify-center gap-2 bg-accent px-6 py-2.5 text-xs font-semibold uppercase tracking-wider text-accent-ink hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-60"
          >
            <Save className="h-4 w-4" aria-hidden="true" />
            {guardando ? "Registrando pedido..." : "Guardar Pedido"}
          </button>
        )}
      </div>
    </form>
  );
}
