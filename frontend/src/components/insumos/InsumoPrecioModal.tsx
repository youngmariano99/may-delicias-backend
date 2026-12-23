"use client";

import { useState } from "react";
import { Calculator, Save, X } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import { CATALOGO_ERRORES_MD } from "@/lib/errors";
import {
  actualizarCostoInsumo,
  previsualizarImpactoInsumo,
  type ImpactoPrecioInsumo,
} from "@/lib/operaciones-api";
import {
  esNumeroDecimalValido,
  formatearMoneda,
  formatearPorcentaje,
  normalizarDecimalEntrada,
  type Insumo,
} from "@/lib/productos-api";

interface InsumoPrecioModalProps {
  insumo: Insumo;
  onClose: () => void;
  onActualizado: (actualizado: Insumo) => void;
}

/**
 * Edición rápida de costo de reposición con previsualización en vivo de productos afectados.
 */
export function InsumoPrecioModal({
  insumo,
  onClose,
  onActualizado,
}: InsumoPrecioModalProps) {
  const [nuevoCosto, setNuevoCosto] = useState(String(insumo.costo_reposicion));
  const [impacto, setImpacto] = useState<ImpactoPrecioInsumo | null>(null);
  const [calculando, setCalculando] = useState(false);
  const [guardando, setGuardando] = useState(false);
  const [error, setError] = useState<ErrorAmigable | null>(null);

  async function manejarPrevisualizar() {
    setError(null);
    if (!esNumeroDecimalValido(nuevoCosto)) {
      setError({
        codigo: "MD-INSU-003",
        mensaje: CATALOGO_ERRORES_MD["MD-INSU-003"],
        requestId: null,
      });
      return;
    }

    setCalculando(true);
    try {
      const res = await previsualizarImpactoInsumo(
        insumo.id,
        normalizarDecimalEntrada(nuevoCosto)
      );
      setImpacto(res);
    } catch (err) {
      setError(normalizarErrorCliente(err));
    } finally {
      setCalculando(false);
    }
  }

  async function manejarConfirmar() {
    setError(null);
    if (!esNumeroDecimalValido(nuevoCosto)) {
      setError({
        codigo: "MD-INSU-003",
        mensaje: CATALOGO_ERRORES_MD["MD-INSU-003"],
        requestId: null,
      });
      return;
    }

    setGuardando(true);
    try {
      const actualizado = await actualizarCostoInsumo(
        insumo.id,
        normalizarDecimalEntrada(nuevoCosto)
      );
      onActualizado(actualizado);
    } catch (err) {
      setError(normalizarErrorCliente(err));
      setGuardando(false);
    }
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="titulo-modal-precio-insumo"
      className="fixed inset-0 z-50 flex items-center justify-center bg-canvas/85 p-4"
    >
      <div className="max-h-[90vh] w-full max-w-2xl space-y-5 overflow-y-auto border border-border-strong bg-surface p-5 sm:p-6">
        <div className="flex items-start justify-between gap-3 border-b border-border pb-4">
          <div className="space-y-1">
            <p className="swiss-kicker">
              Actualización de costo · {insumo.unidad_medida}
            </p>
            <h2 id="titulo-modal-precio-insumo" className="text-base font-semibold text-ink">
              {insumo.nombre}
            </h2>
            <p className="swiss-num font-mono text-xs text-ink-muted">
              Costo actual: {formatearMoneda(insumo.costo_reposicion)}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar editor de precio"
            className="p-1 text-ink-secondary hover:text-ink"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        {error ? <ErrorBanner error={error} onDismiss={() => setError(null)} /> : null}

        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="flex-1 space-y-1.5">
            <label
              htmlFor="input-nuevo-costo-insumo"
              className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
            >
              Nuevo costo de reposición (ARS)
            </label>
            <input
              id="input-nuevo-costo-insumo"
              type="text"
              inputMode="decimal"
              value={nuevoCosto}
              onChange={(event) => {
                setNuevoCosto(event.target.value);
                setImpacto(null);
              }}
              disabled={guardando}
              className="swiss-num w-full border border-border-strong bg-canvas px-3 py-2.5 font-mono text-sm text-ink focus:border-accent"
            />
          </div>

          <button
            type="button"
            onClick={() => void manejarPrevisualizar()}
            disabled={calculando || guardando}
            className="inline-flex items-center justify-center gap-2 border border-accent bg-canvas px-4 py-2.5 text-xs font-semibold uppercase tracking-wider text-accent hover:bg-accent hover:text-accent-ink disabled:opacity-50"
          >
            <Calculator className="h-3.5 w-3.5" aria-hidden="true" />
            {calculando ? "Calculando..." : "Ver impacto"}
          </button>
        </div>

        {impacto ? (
          <div className="space-y-3 border-t border-border pt-4">
            <p className="swiss-kicker">
              Productos afectados ({impacto.productos_afectados.length})
            </p>

            {impacto.productos_afectados.length === 0 ? (
              <p className="text-xs text-ink-muted">
                Ningún producto activo con receta Nivel 2 se ve afectado por este insumo.
              </p>
            ) : (
              <ul className="divide-y divide-border border border-border bg-canvas">
                {impacto.productos_afectados.map((prod) => (
                  <li key={prod.producto_id} className="space-y-1.5 p-3.5 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-medium text-ink">
                        {prod.nombre} <span className="font-mono text-ink-muted">({prod.sku})</span>
                      </span>
                      <span className="swiss-num font-mono text-ink-secondary">
                        Venta: {formatearMoneda(prod.precio_venta)}
                      </span>
                    </div>
                    <div className="flex flex-wrap gap-4 font-mono">
                      <span className="text-ink-secondary">
                        Costo: {formatearMoneda(prod.costo_actual)} →{" "}
                        <strong className="text-ink">{formatearMoneda(prod.costo_proyectado)}</strong>
                      </span>
                      <span className="text-ink-secondary">
                        Margen: {formatearPorcentaje(prod.margen_actual_pct)} →{" "}
                        <strong className="text-accent">
                          {formatearPorcentaje(prod.margen_proyectado_pct)}
                        </strong>
                      </span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        ) : null}

        <div className="flex flex-col-reverse gap-2 border-t border-border pt-4 sm:flex-row sm:justify-end">
          <button
            type="button"
            onClick={onClose}
            disabled={guardando}
            className="border border-border-strong bg-canvas px-4 py-2 text-xs font-semibold uppercase tracking-wider text-ink-secondary hover:text-ink"
          >
            Cancelar
          </button>
          <button
            type="button"
            onClick={() => void manejarConfirmar()}
            disabled={guardando}
            className="inline-flex items-center justify-center gap-2 bg-accent px-5 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink hover:bg-accent-hover disabled:opacity-60"
          >
            <Save className="h-3.5 w-3.5" aria-hidden="true" />
            {guardando ? "Actualizando..." : "Confirmar nuevo precio"}
          </button>
        </div>
      </div>
    </div>
  );
}
