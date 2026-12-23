"use client";

import type { CanalOrigen, Cliente } from "@/lib/pedidos-api";

interface NuevoPedidoClienteStepProps {
  tipoCliente: "registrado" | "ocasional";
  onCambiarTipoCliente: (tipo: "registrado" | "ocasional") => void;
  clientes: readonly Cliente[];
  cargandoClientes: boolean;
  clienteId: string;
  onCambiarClienteId: (valor: string) => void;
  clienteOcasional: string;
  onCambiarClienteOcasional: (valor: string) => void;
  canalOrigen: CanalOrigen;
  onCambiarCanal: (valor: CanalOrigen) => void;
  fechaEntrega: string;
  onCambiarFechaEntrega: (valor: string) => void;
  observaciones: string;
  onCambiarObservaciones: (valor: string) => void;
}

/**
 * Paso 1 de /pedidos/nuevo: selección de cliente registrado u ocasional y datos de entrega.
 */
export function NuevoPedidoClienteStep({
  tipoCliente,
  onCambiarTipoCliente,
  clientes,
  cargandoClientes,
  clienteId,
  onCambiarClienteId,
  clienteOcasional,
  onCambiarClienteOcasional,
  canalOrigen,
  onCambiarCanal,
  fechaEntrega,
  onCambiarFechaEntrega,
  observaciones,
  onCambiarObservaciones,
}: NuevoPedidoClienteStepProps) {
  return (
    <section className="space-y-5 border border-border bg-surface p-5 sm:p-6">
      <div className="space-y-1 border-b border-border pb-4">
        <p className="swiss-kicker">Paso 1 de 3</p>
        <h2 className="text-base font-semibold text-ink">Cliente y Entrega</h2>
      </div>

      <div className="grid grid-cols-2 gap-2">
        <button
          type="button"
          onClick={() => onCambiarTipoCliente("registrado")}
          className={`border px-3 py-2 text-xs font-semibold uppercase tracking-wider ${
            tipoCliente === "registrado"
              ? "border-accent bg-accent-muted text-ink"
              : "border-border bg-canvas text-ink-secondary"
          }`}
        >
          Cliente registrado
        </button>
        <button
          type="button"
          onClick={() => onCambiarTipoCliente("ocasional")}
          className={`border px-3 py-2 text-xs font-semibold uppercase tracking-wider ${
            tipoCliente === "ocasional"
              ? "border-accent bg-accent-muted text-ink"
              : "border-border bg-canvas text-ink-secondary"
          }`}
        >
          Cliente ocasional
        </button>
      </div>

      {tipoCliente === "registrado" ? (
        <div className="space-y-1.5">
          <label
            htmlFor="pedido-cliente-id"
            className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
          >
            Seleccionar cliente (opcional)
          </label>
          <select
            id="pedido-cliente-id"
            value={clienteId}
            onChange={(event) => onCambiarClienteId(event.target.value)}
            disabled={cargandoClientes}
            className="w-full border border-border-strong bg-canvas px-3 py-2.5 text-sm text-ink focus:border-accent"
          >
            <option value="">
              {cargandoClientes ? "Cargando clientes..." : "Mostrador / Sin cliente asignado"}
            </option>
            {clientes.map((cli) => (
              <option key={cli.id} value={String(cli.id)}>
                {cli.nombre}
                {cli.whatsapp ? ` (${cli.whatsapp})` : ""}
              </option>
            ))}
          </select>
        </div>
      ) : (
        <div className="space-y-1.5">
          <label
            htmlFor="pedido-cliente-ocasional"
            className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
          >
            Nombre del cliente ocasional
          </label>
          <input
            id="pedido-cliente-ocasional"
            type="text"
            maxLength={150}
            value={clienteOcasional}
            onChange={(event) => onCambiarClienteOcasional(event.target.value)}
            placeholder="Ej: Laura (Messenger)"
            className="w-full border border-border-strong bg-canvas px-3 py-2.5 text-sm text-ink placeholder:text-ink-muted focus:border-accent"
          />
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="space-y-1.5">
          <label
            htmlFor="pedido-canal"
            className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
          >
            Canal de origen
          </label>
          <select
            id="pedido-canal"
            value={canalOrigen}
            onChange={(event) => onCambiarCanal(event.target.value as CanalOrigen)}
            className="w-full border border-border-strong bg-canvas px-3 py-2.5 text-sm text-ink focus:border-accent"
          >
            <option value="WHATSAPP">WhatsApp</option>
            <option value="MESSENGER">Messenger</option>
            <option value="MOSTRADOR">Mostrador</option>
          </select>
        </div>

        <div className="space-y-1.5">
          <label
            htmlFor="pedido-fecha-entrega"
            className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
          >
            Fecha y hora de entrega (opcional)
          </label>
          <input
            id="pedido-fecha-entrega"
            type="datetime-local"
            value={fechaEntrega}
            onChange={(event) => onCambiarFechaEntrega(event.target.value)}
            className="w-full border border-border-strong bg-canvas px-3 py-2.5 font-mono text-sm text-ink focus:border-accent"
          />
        </div>
      </div>

      <div className="space-y-1.5">
        <label
          htmlFor="pedido-observaciones"
          className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
        >
          Observaciones (opcional)
        </label>
        <textarea
          id="pedido-observaciones"
          rows={2}
          value={observaciones}
          onChange={(event) => onCambiarObservaciones(event.target.value)}
          placeholder="Sin aceitunas, retira a las 20:30..."
          className="w-full border border-border-strong bg-canvas px-3 py-2 text-sm text-ink placeholder:text-ink-muted focus:border-accent"
        />
      </div>
    </section>
  );
}
