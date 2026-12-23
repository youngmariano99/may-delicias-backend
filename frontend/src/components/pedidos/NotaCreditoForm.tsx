"use client";

import { useState, type FormEvent } from "react";
import { FileMinus2 } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import { CATALOGO_ERRORES_MD } from "@/lib/errors";
import {
  emitirNotaCredito,
  formatearFechaHora,
  type NotaCredito,
} from "@/lib/pedidos-api";
import {
  esNumeroDecimalValido,
  formatearMoneda,
  normalizarDecimalEntrada,
} from "@/lib/productos-api";

interface NotaCreditoFormProps {
  ventaId: number;
  saldoDisponible: number;
  notasExistentes: readonly NotaCredito[];
  onNotaEmitida: (nota: NotaCredito) => void;
}

/**
 * Emisión inmutable (Append-Only) de notas de crédito para anulaciones totales o parciales.
 */
export function NotaCreditoForm({
  ventaId,
  saldoDisponible,
  notasExistentes,
  onNotaEmitida,
}: NotaCreditoFormProps) {
  const [monto, setMonto] = useState("");
  const [motivo, setMotivo] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [error, setError] = useState<ErrorAmigable | null>(null);

  async function manejarEmitir(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    if (!esNumeroDecimalValido(monto) || !motivo.trim()) {
      setError({
        codigo: "MD-CORE-001",
        mensaje: CATALOGO_ERRORES_MD["MD-CORE-001"],
        requestId: null,
      });
      return;
    }

    const montoNorm = normalizarDecimalEntrada(monto);
    const montoNum = Number(montoNorm);
    if (montoNum <= 0) {
      setError({
        codigo: "MD-CORE-001",
        mensaje: CATALOGO_ERRORES_MD["MD-CORE-001"],
        requestId: null,
      });
      return;
    }
    if (montoNum > saldoDisponible + 0.0001) {
      setError({
        codigo: "MD-VENT-006",
        mensaje: CATALOGO_ERRORES_MD["MD-VENT-006"],
        requestId: null,
      });
      return;
    }

    setEnviando(true);
    try {
      const nueva = await emitirNotaCredito({
        venta_id: ventaId,
        monto: montoNorm,
        motivo: motivo.trim(),
      });
      onNotaEmitida(nueva);
      setMonto("");
      setMotivo("");
    } catch (err) {
      setError(normalizarErrorCliente(err));
    } finally {
      setEnviando(false);
    }
  }

  return (
    <section
      aria-labelledby="titulo-notas-credito"
      className="space-y-5 border border-border bg-surface p-5 sm:p-6"
    >
      <div className="flex flex-col gap-2 border-b border-border pb-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="space-y-1">
          <p className="swiss-kicker">Inmutabilidad Append-Only · POST /notas-credito</p>
          <h2 id="titulo-notas-credito" className="flex items-center gap-2 text-base font-semibold text-ink">
            <FileMinus2 className="h-4 w-4 text-accent" aria-hidden="true" />
            Notas de Crédito y Anulaciones
          </h2>
        </div>
        <p className="swiss-num font-mono text-xs text-ink-secondary">
          Saldo disponible: <strong className="text-ink">{formatearMoneda(saldoDisponible)}</strong>
        </p>
      </div>

      {notasExistentes.length > 0 ? (
        <ul className="divide-y divide-border border border-border bg-canvas">
          {notasExistentes.map((nc) => (
            <li
              key={nc.id}
              className="flex flex-col gap-1 p-3.5 sm:flex-row sm:items-center sm:justify-between"
            >
              <div>
                <p className="font-mono text-xs text-ink-muted">
                  NC #{nc.id} · {formatearFechaHora(nc.creado_en)}
                </p>
                <p className="text-sm text-ink">{nc.motivo}</p>
              </div>
              <span className="swiss-num font-mono text-sm font-semibold text-accent">
                - {formatearMoneda(nc.monto)}
              </span>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-xs text-ink-muted">
          Este pedido no registra notas de crédito emitidas.
        </p>
      )}

      {saldoDisponible > 0 ? (
        <form onSubmit={(event) => void manejarEmitir(event)} noValidate className="space-y-4 border-t border-border pt-4">
          {error ? <ErrorBanner error={error} onDismiss={() => setError(null)} /> : null}

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <label
                  htmlFor="nc-monto"
                  className="text-xs font-semibold uppercase tracking-wider text-ink-secondary"
                >
                  Monto a anular
                </label>
                <button
                  type="button"
                  onClick={() => setMonto(saldoDisponible.toFixed(2))}
                  className="font-mono text-[11px] uppercase tracking-wider text-accent hover:text-accent-hover"
                >
                  Total
                </button>
              </div>
              <input
                id="nc-monto"
                type="text"
                inputMode="decimal"
                value={monto}
                onChange={(event) => setMonto(event.target.value)}
                disabled={enviando}
                placeholder="0.00"
                className="swiss-num w-full border border-border-strong bg-canvas px-3 py-2 font-mono text-sm text-ink focus:border-accent"
              />
            </div>

            <div className="space-y-1.5 sm:col-span-2">
              <label
                htmlFor="nc-motivo"
                className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
              >
                Motivo de anulación o devolución
              </label>
              <input
                id="nc-motivo"
                type="text"
                value={motivo}
                onChange={(event) => setMotivo(event.target.value)}
                disabled={enviando}
                placeholder="Ej: Cancelación solicitada por el cliente"
                className="w-full border border-border-strong bg-canvas px-3 py-2 text-sm text-ink placeholder:text-ink-muted focus:border-accent"
              />
            </div>
          </div>

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={enviando}
              className="inline-flex items-center gap-2 bg-accent px-5 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink hover:bg-accent-hover disabled:opacity-60"
            >
              {enviando ? "Emitiendo..." : "Emitir Nota de Crédito"}
            </button>
          </div>
        </form>
      ) : (
        <p className="border border-border bg-canvas px-3.5 py-2.5 font-mono text-xs text-ink-muted">
          El total de esta venta ya fue compensado completamente con notas de crédito.
        </p>
      )}
    </section>
  );
}
