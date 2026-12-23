import Link from "next/link";
import { Suspense } from "react";
import { Plus } from "lucide-react";
import { PageHeader } from "@/components/PageHeader";
import { PedidosCuaderno } from "@/components/pedidos/PedidosCuaderno";

export default function PedidosPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="02"
        modulo="Cuaderno Digital"
        titulo="Pedidos y Ventas"
        descripcion="Filtros por estado de pedido y cobro, transiciones en 1 clic y disparo inmediato de plantillas WhatsApp interpoladas."
        acciones={
          <Link
            href="/pedidos/nuevo"
            className="inline-flex items-center gap-2 bg-accent px-4 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink transition-colors hover:bg-accent-hover"
          >
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            Nuevo Pedido
          </Link>
        }
      />

      <Suspense
        fallback={
          <p className="border border-border bg-surface p-6 text-sm text-ink-secondary">
            Cargando cuaderno de pedidos...
          </p>
        }
      >
        <PedidosCuaderno />
      </Suspense>
    </div>
  );
}
