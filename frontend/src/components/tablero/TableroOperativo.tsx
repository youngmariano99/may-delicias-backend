"use client";

import { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import {
  calcularRangoPeriodo,
  obtenerRankingProductos,
  obtenerResumenFinanciero,
  type RankingProductosResponse,
  type ResumenFinanciero,
} from "@/lib/operaciones-api";
import { formatearMoneda, formatearPorcentaje } from "@/lib/productos-api";

type PeriodoTablero = "semanal" | "mensual";
type CriterioRanking = "margen" | "volumen";

export function TableroOperativo() {
  const [periodo, setPeriodo] = useState<PeriodoTablero>("mensual");
  const [ordenRanking, setOrdenRanking] = useState<CriterioRanking>("margen");
  const [resumen, setResumen] = useState<ResumenFinanciero | null>(null);
  const [ranking, setRanking] = useState<RankingProductosResponse | null>(null);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<ErrorAmigable | null>(null);

  const cargarDatos = useCallback(
    async (signal?: AbortSignal) => {
      const { desde, hasta } = calcularRangoPeriodo(periodo);
      const [res, rank] = await Promise.all([
        obtenerResumenFinanciero(desde, hasta, signal),
        obtenerRankingProductos(desde, hasta, ordenRanking, 10, signal),
      ]);
      return { res, rank };
    },
    [periodo, ordenRanking]
  );

  useEffect(() => {
    let activo = true;
    const controller = new AbortController();

    cargarDatos(controller.signal)
      .then(({ res, rank }) => {
        if (!activo || controller.signal.aborted) return;
        setResumen(res);
        setRanking(rank);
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
  }, [cargarDatos]);

  async function recargar() {
    setCargando(true);
    setError(null);
    try {
      const { res, rank } = await cargarDatos();
      setResumen(res);
      setRanking(rank);
    } catch (err) {
      setError(normalizarErrorCliente(err));
    } finally {
      setCargando(false);
    }
  }

  return (
    <div className="space-y-8">
      {/* Selector de período Semanal / Mensual */}
      <div className="flex flex-col gap-3 border border-border bg-surface p-4 sm:flex-row sm:items-center sm:justify-between">
        <div role="tablist" aria-label="Período del tablero" className="grid grid-cols-2 gap-2 sm:flex">
          {(["semanal", "mensual"] as const).map((op) => {
            const activo = periodo === op;
            return (
              <button
                key={op}
                type="button"
                role="tab"
                aria-selected={activo}
                onClick={() => {
                  setCargando(true);
                  setPeriodo(op);
                }}
                className={`border px-4 py-2 font-mono text-xs font-semibold uppercase tracking-wider transition-colors ${
                  activo
                    ? "border-accent bg-accent text-accent-ink"
                    : "border-border-strong bg-canvas text-ink-secondary hover:text-ink"
                }`}
              >
                {op === "semanal" ? "Semanal (7d)" : "Mensual (30d)"}
              </button>
            );
          })}
        </div>

        <div className="flex items-center justify-between gap-3 sm:justify-end">
          {resumen ? (
            <span className="swiss-num font-mono text-xs text-ink-muted">
              {resumen.desde} → {resumen.hasta}
            </span>
          ) : null}
          <button
            type="button"
            onClick={() => void recargar()}
            disabled={cargando}
            className="inline-flex items-center gap-1.5 border border-border-strong bg-canvas px-3 py-2 text-xs font-semibold uppercase tracking-wider text-ink-secondary hover:text-ink disabled:opacity-60"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${cargando ? "animate-spin" : ""}`} aria-hidden="true" />
            Actualizar
          </button>
        </div>
      </div>

      {error ? <ErrorBanner error={error} onRetry={() => void recargar()} /> : null}

      {/* KPIs de rentabilidad */}
      <section aria-label="Indicadores financieros" className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <article className="border border-border bg-surface p-5">
          <p className="swiss-kicker">Ventas cobradas netas</p>
          <p className="swiss-num mt-2 font-mono text-2xl font-semibold text-ink">
            {cargando ? "—" : formatearMoneda(resumen?.ventas_cobradas_netas)}
          </p>
          <p className="mt-1.5 text-xs text-ink-muted">
            {resumen ? `${resumen.cantidad_ventas} pedido(s) en el período` : "Neto de notas de crédito"}
          </p>
        </article>

        <article className="border border-border bg-surface p-5">
          <p className="swiss-kicker">Saldo pendiente de cobro</p>
          <p className="swiss-num mt-2 font-mono text-2xl font-semibold text-ink">
            {cargando ? "—" : formatearMoneda(resumen?.saldo_pendiente_cobro)}
          </p>
          <p className="mt-1.5 text-xs text-ink-muted">Pedidos abiertos o con seña parcial</p>
        </article>

        <article className="border border-accent/60 bg-surface p-5">
          <p className="swiss-kicker text-accent">Ganancia neta estimada</p>
          <p className="swiss-num mt-2 font-mono text-2xl font-semibold text-accent">
            {cargando ? "—" : formatearMoneda(resumen?.ganancia_neta_estimada)}
          </p>
          <p className="mt-1.5 text-xs text-ink-muted">Ventas cobradas menos compras de insumos</p>
        </article>

        <article className="border border-border bg-surface p-5">
          <p className="swiss-kicker">Costo histórico vendido</p>
          <p className="swiss-num mt-2 font-mono text-xl font-semibold text-ink-secondary">
            {cargando ? "—" : formatearMoneda(resumen?.costo_historico_vendido)}
          </p>
          <p className="mt-1.5 text-xs text-ink-muted">Calculado con costo_unitario congelado</p>
        </article>

        <article className="border border-border bg-surface p-5">
          <p className="swiss-kicker">Compras de insumos</p>
          <p className="swiss-num mt-2 font-mono text-xl font-semibold text-ink-secondary">
            {cargando ? "—" : formatearMoneda(resumen?.total_compras)}
          </p>
          <p className="mt-1.5 text-xs text-ink-muted">
            {resumen ? `${resumen.cantidad_compras} compra(s) registrada(s)` : "Egresos del período"}
          </p>
        </article>

        <article className="border border-border bg-surface p-5">
          <p className="swiss-kicker">Ganancia bruta histórica</p>
          <p className="swiss-num mt-2 font-mono text-xl font-semibold text-ink">
            {cargando ? "—" : formatearMoneda(resumen?.ganancia_bruta_historica)}
          </p>
          <p className="mt-1.5 text-xs text-ink-muted">
            Anulaciones (NC): {cargando ? "—" : formatearMoneda(resumen?.total_notas_credito)}
          </p>
        </article>
      </section>

      {/* Ranking de Productos */}
      <section aria-labelledby="titulo-ranking" className="space-y-4 border border-border bg-surface p-5 sm:p-6">
        <div className="flex flex-col gap-3 border-b border-border pb-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="swiss-kicker">Rentabilidad por producto · GET /reportes/ranking</p>
            <h2 id="titulo-ranking" className="mt-1 text-base font-semibold text-ink">
              Ranking de Productos
            </h2>
          </div>

          <div className="grid grid-cols-2 gap-2 sm:flex">
            {(["margen", "volumen"] as const).map((criterio) => (
              <button
                key={criterio}
                type="button"
                onClick={() => {
                  setCargando(true);
                  setOrdenRanking(criterio);
                }}
                className={`border px-3 py-1.5 font-mono text-[11px] font-semibold uppercase tracking-wider ${
                  ordenRanking === criterio
                    ? "border-accent bg-accent-muted text-ink"
                    : "border-border bg-canvas text-ink-secondary hover:text-ink"
                }`}
              >
                Por {criterio}
              </button>
            ))}
          </div>
        </div>

        {cargando ? (
          <p className="text-sm text-ink-secondary">Calculando ranking del período...</p>
        ) : !ranking || ranking.productos.length === 0 ? (
          <p className="text-sm text-ink-muted">
            No se registraron ventas activas en el rango seleccionado.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-border font-mono text-[11px] uppercase tracking-wider text-ink-muted">
                  <th className="py-2.5 pr-4">Producto</th>
                  <th className="px-3 py-2.5 text-right">Unid.</th>
                  <th className="px-3 py-2.5 text-right">Ingresos</th>
                  <th className="px-3 py-2.5 text-right">Margen $</th>
                  <th className="pl-3 py-2.5 text-right">Margen %</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {ranking.productos.map((prod) => (
                  <tr key={prod.producto_id}>
                    <td className="py-3 pr-4">
                      <p className="font-medium text-ink">{prod.nombre}</p>
                      <p className="font-mono text-[11px] text-ink-muted">{prod.sku}</p>
                    </td>
                    <td className="swiss-num px-3 py-3 text-right font-mono text-ink">
                      {Number(prod.unidades_vendidas)}
                    </td>
                    <td className="swiss-num px-3 py-3 text-right font-mono text-ink-secondary">
                      {formatearMoneda(prod.ingresos_brutos)}
                    </td>
                    <td className="swiss-num px-3 py-3 text-right font-mono font-semibold text-ink">
                      {formatearMoneda(prod.margen_total)}
                    </td>
                    <td className="swiss-num pl-3 py-3 text-right font-mono font-semibold text-accent">
                      {formatearPorcentaje(prod.margen_pct)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
