"use client";

import { useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import {
  calcularEstimacionBatch,
  type ModoReceta,
  type RecetaItemDraft,
} from "@/lib/producto-form-utils";
import {
  formatearMoneda,
  formatearPorcentaje,
  type Insumo,
} from "@/lib/productos-api";

interface RecetaProgresivaSectionProps {
  modo: ModoReceta;
  onCambiarModo: (modo: ModoReceta) => void;
  insumosDisponibles: readonly Insumo[];
  cargandoInsumos: boolean;
  items: readonly RecetaItemDraft[];
  onCambiarItems: (items: RecetaItemDraft[]) => void;
  rindeUnidades: string;
  onCambiarRinde: (valor: string) => void;
  precioVenta: string;
  deshabilitado?: boolean;
}

const OPCIONES_MODO: readonly { id: ModoReceta; etiqueta: string; detalle: string }[] = [
  { id: "ninguna", etiqueta: "Sin receta", detalle: "Alta rápida solo con costo manual" },
  { id: "nivel1", etiqueta: "Nivel 1 · Insumos", detalle: "Solo materias primas, sin cantidades" },
  { id: "nivel2", etiqueta: "Nivel 2 · Costeo", detalle: "Cantidades, merma % y rinde" },
];

/**
 * Constructor progresivo de recetas (Sin receta / Nivel 1 / Nivel 2 Batch Costing).
 */
export function RecetaProgresivaSection({
  modo,
  onCambiarModo,
  insumosDisponibles,
  cargandoInsumos,
  items,
  onCambiarItems,
  rindeUnidades,
  onCambiarRinde,
  precioVenta,
  deshabilitado = false,
}: RecetaProgresivaSectionProps) {
  const [insumoSeleccionado, setInsumoSeleccionado] = useState("");

  const insumosPorId = new Map(insumosDisponibles.map((insumo) => [insumo.id, insumo]));
  const idsUsados = new Set(items.map((item) => item.insumoId));
  const insumosRestantes = insumosDisponibles.filter((insumo) => !idsUsados.has(insumo.id));

  const estimacion =
    modo === "nivel2"
      ? calcularEstimacionBatch(items, insumosPorId, rindeUnidades, precioVenta)
      : null;

  function agregarInsumo() {
    const id = Number(insumoSeleccionado);
    if (!Number.isInteger(id) || id <= 0 || idsUsados.has(id)) return;
    onCambiarItems([...items, { insumoId: id, cantidadTanda: "", mermaPct: "0" }]);
    setInsumoSeleccionado("");
  }

  function quitarInsumo(insumoId: number) {
    onCambiarItems(items.filter((item) => item.insumoId !== insumoId));
  }

  function actualizarItem(insumoId: number, campo: "cantidadTanda" | "mermaPct", valor: string) {
    onCambiarItems(
      items.map((item) => (item.insumoId === insumoId ? { ...item, [campo]: valor } : item))
    );
  }

  return (
    <section
      aria-labelledby="titulo-receta-progresiva"
      className="space-y-5 border border-border bg-surface p-5 sm:p-6"
    >
      <div className="space-y-1 border-b border-border pb-4">
        <p className="swiss-kicker">Paso opcional · Divulgación progresiva</p>
        <h2 id="titulo-receta-progresiva" className="text-base font-semibold text-ink">
          Receta Gastronómica
        </h2>
        <p className="text-xs leading-relaxed text-ink-secondary">
          Guardá el producto sin receta, vinculá solo insumos (Nivel 1) o completá cantidades,
          merma y rendimiento por tanda (Nivel 2).
        </p>
      </div>

      <div
        role="radiogroup"
        aria-label="Nivel de detalle de la receta"
        className="grid grid-cols-1 gap-2 sm:grid-cols-3"
      >
        {OPCIONES_MODO.map((opcion) => {
          const activo = modo === opcion.id;
          return (
            <button
              key={opcion.id}
              type="button"
              role="radio"
              aria-checked={activo}
              disabled={deshabilitado}
              onClick={() => onCambiarModo(opcion.id)}
              className={`border p-3 text-left transition-colors ${
                activo
                  ? "border-accent bg-accent-muted text-ink"
                  : "border-border bg-canvas text-ink-secondary hover:border-border-strong hover:text-ink"
              }`}
            >
              <span className="block text-xs font-semibold uppercase tracking-wider">
                {opcion.etiqueta}
              </span>
              <span className="mt-1 block text-[11px] text-ink-muted">{opcion.detalle}</span>
            </button>
          );
        })}
      </div>

      {modo !== "ninguna" ? (
        <div className="space-y-4">
          {modo === "nivel2" ? (
            <div className="max-w-xs space-y-1.5">
              <label
                htmlFor="producto-rinde"
                className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
              >
                Rinde por tanda (unidades) <span className="text-accent">*</span>
              </label>
              <input
                id="producto-rinde"
                type="text"
                inputMode="decimal"
                value={rindeUnidades}
                onChange={(event) => onCambiarRinde(event.target.value)}
                disabled={deshabilitado}
                placeholder="Ej: 12"
                className="swiss-num w-full border border-border-strong bg-canvas px-3 py-2 text-sm text-ink placeholder:text-ink-muted focus:border-accent"
              />
            </div>
          ) : null}

          <div className="flex flex-col gap-2 sm:flex-row">
            <select
              aria-label="Seleccionar insumo para la receta"
              value={insumoSeleccionado}
              onChange={(event) => setInsumoSeleccionado(event.target.value)}
              disabled={deshabilitado || cargandoInsumos || insumosRestantes.length === 0}
              className="min-w-0 flex-1 border border-border-strong bg-canvas px-3 py-2.5 text-sm text-ink focus:border-accent disabled:opacity-60"
            >
              <option value="">
                {cargandoInsumos
                  ? "Cargando insumos..."
                  : insumosRestantes.length === 0
                    ? "No quedan insumos disponibles"
                    : "Elegí un insumo para vincular"}
              </option>
              {insumosRestantes.map((insumo) => (
                <option key={insumo.id} value={String(insumo.id)}>
                  {insumo.nombre} ({insumo.unidad_medida} · {formatearMoneda(insumo.costo_reposicion)})
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={agregarInsumo}
              disabled={deshabilitado || !insumoSeleccionado}
              className="inline-flex shrink-0 items-center justify-center gap-1.5 border border-accent bg-canvas px-4 py-2.5 text-xs font-semibold uppercase tracking-wider text-accent transition-colors hover:bg-accent hover:text-accent-ink disabled:cursor-not-allowed disabled:opacity-40"
            >
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              Agregar insumo
            </button>
          </div>

          {items.length === 0 ? (
            <p className="border border-dashed border-border px-4 py-3 text-xs text-ink-muted">
              Todavía no agregaste insumos. Elegí uno arriba y tocá &ldquo;Agregar insumo&rdquo;.
            </p>
          ) : (
            <ul className="space-y-2.5">
              {items.map((item) => {
                const insumo = insumosPorId.get(item.insumoId);
                return (
                  <li key={item.insumoId} className="space-y-3 border border-border bg-canvas p-3.5">
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-ink">
                          {insumo?.nombre ?? `Insumo #${item.insumoId}`}
                        </p>
                        <p className="swiss-num font-mono text-[11px] text-ink-muted">
                          {insumo
                            ? `Unidad: ${insumo.unidad_medida} · Reposición: ${formatearMoneda(insumo.costo_reposicion)}`
                            : "Insumo vinculado"}
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() => quitarInsumo(item.insumoId)}
                        disabled={deshabilitado}
                        aria-label={`Quitar ${insumo?.nombre ?? "insumo"}`}
                        className="shrink-0 p-1.5 text-ink-muted transition-colors hover:text-accent"
                      >
                        <Trash2 className="h-4 w-4" aria-hidden="true" />
                      </button>
                    </div>

                    {modo === "nivel2" ? (
                      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                        <div className="space-y-1">
                          <label
                            htmlFor={`cantidad-${item.insumoId}`}
                            className="block font-mono text-[11px] uppercase tracking-wider text-ink-secondary"
                          >
                            Cantidad tanda ({insumo?.unidad_medida ?? "u"}) *
                          </label>
                          <input
                            id={`cantidad-${item.insumoId}`}
                            type="text"
                            inputMode="decimal"
                            value={item.cantidadTanda}
                            onChange={(event) =>
                              actualizarItem(item.insumoId, "cantidadTanda", event.target.value)
                            }
                            disabled={deshabilitado}
                            placeholder="Ej: 1.5"
                            className="swiss-num w-full border border-border bg-surface px-3 py-2 text-sm text-ink focus:border-accent"
                          />
                        </div>
                        <div className="space-y-1">
                          <label
                            htmlFor={`merma-${item.insumoId}`}
                            className="block font-mono text-[11px] uppercase tracking-wider text-ink-secondary"
                          >
                            Merma % (0 a &lt;100)
                          </label>
                          <input
                            id={`merma-${item.insumoId}`}
                            type="text"
                            inputMode="decimal"
                            value={item.mermaPct}
                            onChange={(event) =>
                              actualizarItem(item.insumoId, "mermaPct", event.target.value)
                            }
                            disabled={deshabilitado}
                            placeholder="0"
                            className="swiss-num w-full border border-border bg-surface px-3 py-2 text-sm text-ink focus:border-accent"
                          />
                        </div>
                      </div>
                    ) : null}
                  </li>
                );
              })}
            </ul>
          )}

          {estimacion ? (
            <dl className="grid grid-cols-1 gap-3 border-t border-border pt-4 sm:grid-cols-3">
              <div className="border border-border bg-canvas p-3">
                <dt className="swiss-kicker">Costo por tanda</dt>
                <dd className="swiss-num mt-1 font-mono text-sm font-semibold text-ink">
                  {formatearMoneda(estimacion.costoTanda)}
                </dd>
              </div>
              <div className="border border-border bg-canvas p-3">
                <dt className="swiss-kicker">Costo unitario est.</dt>
                <dd className="swiss-num mt-1 font-mono text-sm font-semibold text-ink">
                  {formatearMoneda(estimacion.costoUnitario)}
                </dd>
              </div>
              <div className="border border-border bg-canvas p-3">
                <dt className="swiss-kicker">Margen estimado</dt>
                <dd className="swiss-num mt-1 font-mono text-sm font-semibold text-accent">
                  {formatearPorcentaje(estimacion.margenPct)}
                </dd>
              </div>
            </dl>
          ) : null}
        </div>
      ) : null}
    </section>
  );
}
