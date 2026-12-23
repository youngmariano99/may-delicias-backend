import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { PageHeader } from "@/components/PageHeader";
import { RUTAS_NAVEGACION } from "@/lib/navigation";

const METRICAS_BASE = [
  { etiqueta: "Ventas cobradas", valor: "$ 0,00", detalle: "Neto descontando notas de crédito" },
  { etiqueta: "Pendientes de cobro", valor: "$ 0,00", detalle: "Pedidos activos con saldo abierto" },
  { etiqueta: "Costo estimado", valor: "$ 0,00", detalle: "Calculado sobre costo congelado" },
  { etiqueta: "Ganancia neta", valor: "$ 0,00", detalle: "Ventas cobradas menos costo y compras" },
] as const;

export default function HomePage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="01"
        modulo="Tablero Principal"
        titulo="Panel de Números Claros"
        descripcion="Resumen operativo semanal y mensual, ranking por margen y accesos rápidos a las operaciones críticas de May Delicias."
        acciones={
          <>
            <Link
              href="/pedidos"
              className="inline-flex items-center gap-2 bg-accent px-4 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink transition-colors hover:bg-accent-hover"
            >
              Nuevo Pedido
              <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
            <Link
              href="/insumos"
              className="inline-flex items-center gap-2 border border-border-strong bg-surface px-4 py-2 text-xs font-semibold uppercase tracking-wider text-ink transition-colors hover:bg-surface-hover"
            >
              Actualizar Insumo
            </Link>
          </>
        }
      />

      <section aria-label="Indicadores de rentabilidad" className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {METRICAS_BASE.map((metrica) => (
          <article key={metrica.etiqueta} className="border border-border bg-surface p-5">
            <p className="swiss-kicker">{metrica.etiqueta}</p>
            <p className="swiss-num mt-3 font-mono text-2xl font-semibold tracking-tight text-ink">
              {metrica.valor}
            </p>
            <p className="mt-2 text-xs text-ink-muted">{metrica.detalle}</p>
          </article>
        ))}
      </section>

      <section aria-labelledby="titulo-mapa-modulos" className="space-y-4">
        <div className="flex items-baseline justify-between border-b border-border pb-3">
          <h2 id="titulo-mapa-modulos" className="text-sm font-semibold uppercase tracking-wider text-ink">
            Mapa Operativo del Sistema
          </h2>
          <span className="font-mono text-xs text-ink-muted">8 módulos</span>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {RUTAS_NAVEGACION.map((ruta) => (
            <Link
              key={ruta.href}
              href={ruta.href}
              className="group flex flex-col justify-between border border-border bg-surface p-4 transition-colors hover:border-border-strong hover:bg-surface-hover"
            >
              <div className="flex items-center justify-between">
                <span className="font-mono text-[11px] text-ink-muted">{ruta.codigo}</span>
                <ArrowUpRight
                  className="h-4 w-4 text-ink-muted transition-colors group-hover:text-accent"
                  aria-hidden="true"
                />
              </div>
              <div className="mt-4 space-y-1">
                <p className="text-sm font-semibold text-ink">{ruta.etiqueta}</p>
                <p className="text-xs text-ink-secondary">{ruta.descripcion}</p>
              </div>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
