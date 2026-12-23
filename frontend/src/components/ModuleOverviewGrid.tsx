export interface ModuloSeccionItem {
  codigo: string;
  titulo: string;
  detalle: string;
  rutaReferencia: string;
}

interface ModuleOverviewGridProps {
  secciones: readonly ModuloSeccionItem[];
}

/**
 * Grilla estructural suiza para presentar las capacidades de cada sección del SITEMAP.
 */
export function ModuleOverviewGrid({ secciones }: ModuleOverviewGridProps) {
  return (
    <section
      aria-label="Submódulos operativos"
      className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3"
    >
      {secciones.map((seccion) => (
        <article
          key={seccion.codigo}
          className="flex flex-col justify-between border border-border bg-surface p-5 transition-colors hover:border-border-strong"
        >
          <div className="space-y-2">
            <p className="swiss-kicker">{seccion.codigo}</p>
            <h2 className="text-base font-semibold tracking-tight text-ink">
              {seccion.titulo}
            </h2>
            <p className="text-sm leading-relaxed text-ink-secondary">
              {seccion.detalle}
            </p>
          </div>
          <p className="mt-5 border-t border-border pt-3 font-mono text-xs text-ink-muted">
            {seccion.rutaReferencia}
          </p>
        </article>
      ))}
    </section>
  );
}
