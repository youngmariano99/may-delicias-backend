import Link from "next/link";
import { ArrowUpRight } from "lucide-react";
import { PageHeader } from "@/components/PageHeader";
import { TableroOperativo } from "@/components/tablero/TableroOperativo";

export default function HomePage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="01"
        modulo="Tablero Principal"
        titulo="Panel de Números Claros"
        descripcion="Rentabilidad consolidada semanal o mensual con costo histórico congelado, ranking de productos y accesos rápidos."
        acciones={
          <>
            <Link
              href="/pedidos/nuevo"
              className="inline-flex items-center gap-2 bg-accent px-4 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink transition-colors hover:bg-accent-hover"
            >
              Nuevo Pedido
              <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
            <Link
              href="/insumos"
              className="inline-flex items-center gap-2 border border-border-strong bg-surface px-4 py-2 text-xs font-semibold uppercase tracking-wider text-ink transition-colors hover:bg-surface-hover"
            >
              Actualizar Precio
            </Link>
          </>
        }
      />

      <TableroOperativo />
    </div>
  );
}
