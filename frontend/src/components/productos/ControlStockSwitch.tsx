"use client";

interface ControlStockSwitchProps {
  controlaStock: boolean;
  stockActual: string;
  onToggle: () => void;
  onCambiarStock: (valor: string) => void;
  deshabilitado?: boolean;
}

/**
 * Switch opcional de control estricto de stock (inicia desactivado por defecto).
 */
export function ControlStockSwitch({
  controlaStock,
  stockActual,
  onToggle,
  onCambiarStock,
  deshabilitado = false,
}: ControlStockSwitchProps) {
  return (
    <div className="space-y-4 border-t border-border pt-4">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-1">
          <p className="text-sm font-medium text-ink">Control estricto de stock</p>
          <p className="text-xs text-ink-secondary">
            Desactivado por defecto para registrar pedidos sin bloqueos de inventario.
          </p>
        </div>

        <button
          type="button"
          role="switch"
          aria-checked={controlaStock}
          aria-label="Activar o desactivar control estricto de stock"
          disabled={deshabilitado}
          onClick={onToggle}
          className={`inline-flex shrink-0 items-center gap-3 border px-3 py-2 text-xs font-semibold uppercase tracking-wider transition-colors ${
            controlaStock
              ? "border-accent bg-accent-muted text-ink"
              : "border-border-strong bg-canvas text-ink-secondary"
          }`}
        >
          <span
            className={`relative inline-flex h-4 w-8 items-center transition-colors ${
              controlaStock ? "bg-accent" : "bg-border-strong"
            }`}
            aria-hidden="true"
          >
            <span
              className={`inline-block h-3 w-3 bg-canvas transition-transform ${
                controlaStock ? "translate-x-4" : "translate-x-0.5"
              }`}
            />
          </span>
          <span>{controlaStock ? "Activado" : "Desactivado"}</span>
        </button>
      </div>

      {controlaStock ? (
        <div className="max-w-xs space-y-1.5">
          <label
            htmlFor="producto-stock-inicial"
            className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
          >
            Stock inicial disponible
          </label>
          <input
            id="producto-stock-inicial"
            name="stock_actual"
            type="text"
            inputMode="decimal"
            value={stockActual}
            onChange={(event) => onCambiarStock(event.target.value)}
            disabled={deshabilitado}
            placeholder="0"
            className="swiss-num w-full border border-border-strong bg-canvas px-3 py-2 font-mono text-sm text-ink focus:border-accent"
          />
        </div>
      ) : null}
    </div>
  );
}
