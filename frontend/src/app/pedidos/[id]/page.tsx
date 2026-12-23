import Link from "next/link";
import { Suspense } from "react";
import { ArrowLeft } from "lucide-react";
import { PageHeader } from "@/components/PageHeader";
import { PedidoDetalleView } from "@/components/pedidos/PedidoDetalleView";

export default function PedidoDetallePage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="02.3"
        modulo="Detalle Inmutable"
        titulo="Detalle del Pedido"
        descripcion="Consulta de precios y costos congelados al momento de la venta, seguimiento de estados y emisión de notas de crédito."
        acciones={
          <Link
            href="/pedidos"
            className="inline-flex items-center gap-1.5 border border-border-strong bg-surface px-3.5 py-2 text-xs font-semibold uppercase tracking-wider text-ink-secondary hover:text-ink"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Volver a Pedidos
          </Link>
        }
      />

      <Suspense
        fallback={
          <p className="border border-border bg-surface p-6 text-sm text-ink-secondary">
            Cargando detalle del pedido...
          </p>
        }
      >
        <PedidoDetalleView />
      </Suspense>
    </div>
  );
}
