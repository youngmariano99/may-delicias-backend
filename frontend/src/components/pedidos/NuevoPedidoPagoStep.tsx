"use client";

import type { EstadoPago, MedioPago } from "@/lib/pedidos-api";
import { formatearMoneda } from "@/lib/productos-api";

interface NuevoPedidoPagoStepProps {
  estadoPago: EstadoPago;
  onCambiarEstadoPago: (valor: EstadoPago) => void;
  medioPago: MedioPago | "";
  onCambiarMedioPago: (valor: MedioPago | "") => void;
  montoSena: string;
  onCambiarMontoSena: (valor: string) => void;
  cantidadItems: number;
  totalEstimado: number;
  claveIdempotencia: string;
  deshabilitado?: boolean;
}

/**
 * Paso 3 de /pedidos/nuevo: estado de pago, seña, medio de pago y resumen con UUID de idempotencia.
 */
export function NuevoPedidoPagoStep({
  estadoPago,
  onCambiarEstadoPago,
  medioPago,
  onCambiarMedioPago,
  montoSena,
  onCambiarMontoSena,
  cantidadItems,
  totalEstimado,
  claveIdempotencia,
  deshabilitado = false,
}: NuevoPedidoPagoStepProps) {
  return (
    <section className="space-y-5 border border-border bg-surface p-5 sm:p-6">
      <div className="space-y-1 border-b border-border pb-4">
        <p className="swiss-kicker">Paso 3 de 3</p>
        <h2 className="text-base font-semibold text-ink">Seña, Medio de Pago y Confirmación</h2>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="space-y-1.5">
          <label
            htmlFor="pedido-estado-pago"
            className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
          >
            Estado de pago
          </label>
          <select
            id="pedido-estado-pago"
            value={estadoPago}
            onChange={(event) => onCambiarEstadoPago(event.target.value as EstadoPago)}
            disabled={deshabilitado}
            className="w-full border border-border-strong bg-canvas px-3 py-2.5 text-sm text-ink focus:border-accent"
          >
            <option value="PENDIENTE">Pendiente de cobro</option>
            <option value="SENA">Seña / Adelanto</option>
            <option value="PAGADO">Pagado completo</option>
          </select>
        </div>

        <div className="space-y-1.5">
          <label
            htmlFor="pedido-medio-pago"
            className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
          >
            Medio de pago
          </label>
          <select
            id="pedido-medio-pago"
            value={medioPago}
            onChange={(event) => onCambiarMedioPago(event.target.value as MedioPago | "")}
            disabled={deshabilitado}
            className="w-full border border-border-strong bg-canvas px-3 py-2.5 text-sm text-ink focus:border-accent"
          >
            <option value="">A definir</option>
            <option value="EFECTIVO">Efectivo</option>
            <option value="MERCADO_PAGO">Mercado Pago</option>
            <option value="CUENTA_DNI">Cuenta DNI</option>
            <option value="TRANSFERENCIA">Transferencia</option>
          </select>
        </div>
      </div>

      {estadoPago === "SENA" ? (
        <div className="max-w-xs space-y-1.5">
          <label
            htmlFor="pedido-monto-sena"
            className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
          >
            Monto de seña (máx. {formatearMoneda(totalEstimado)})
          </label>
          <input
            id="pedido-monto-sena"
            type="text"
            inputMode="decimal"
            value={montoSena}
            onChange={(event) => onCambiarMontoSena(event.target.value)}
            disabled={deshabilitado}
            className="swiss-num w-full border border-border-strong bg-canvas px-3 py-2.5 font-mono text-sm text-ink focus:border-accent"
          />
        </div>
      ) : null}

      <dl className="grid grid-cols-1 gap-3 border-t border-border pt-4 sm:grid-cols-3">
        <div className="border border-border bg-canvas p-3">
          <dt className="swiss-kicker">Ítems cargados</dt>
          <dd className="swiss-num mt-1 font-mono text-sm font-semibold text-ink">
            {cantidadItems} producto(s)
          </dd>
        </div>
        <div className="border border-border bg-canvas p-3">
          <dt className="swiss-kicker">Total TICKET_X</dt>
          <dd className="swiss-num mt-1 font-mono text-sm font-semibold text-accent">
            {formatearMoneda(totalEstimado)}
          </dd>
        </div>
        <div className="border border-border bg-canvas p-3">
          <dt className="swiss-kicker">Idempotencia (UUID)</dt>
          <dd
            className="mt-1 truncate font-mono text-[11px] text-ink-muted"
            title={claveIdempotencia}
          >
            {claveIdempotencia}
          </dd>
        </div>
      </dl>
    </section>
  );
}
