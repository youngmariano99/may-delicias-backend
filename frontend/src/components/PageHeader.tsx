import type { ReactNode } from "react";

interface PageHeaderProps {
  codigo: string;
  modulo: string;
  titulo: string;
  descripcion: string;
  acciones?: ReactNode;
}

/**
 * Encabezado tipográfico suizo con índice de módulo, jerarquía clara y línea estructural.
 */
export function PageHeader({
  codigo,
  modulo,
  titulo,
  descripcion,
  acciones,
}: PageHeaderProps) {
  return (
    <header className="border-b border-border pb-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0 space-y-2">
          <p className="swiss-kicker">
            {codigo} / {modulo}
          </p>
          <h1 className="text-2xl font-semibold tracking-tight text-ink sm:text-3xl">
            {titulo}
          </h1>
          <p className="max-w-2xl text-sm leading-relaxed text-ink-secondary">
            {descripcion}
          </p>
        </div>

        {acciones ? (
          <div className="flex flex-wrap items-center gap-2 sm:shrink-0">
            {acciones}
          </div>
        ) : null}
      </div>
    </header>
  );
}
