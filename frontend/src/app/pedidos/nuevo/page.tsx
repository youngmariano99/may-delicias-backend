import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { PageHeader } from "@/components/PageHeader";
import { NuevoPedidoForm } from "@/components/pedidos/NuevoPedidoForm";

export default function NuevoPedidoPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="02.2"
        modulo="Cuaderno Digital"
        titulo="Nuevo Pedido"
        descripcion="Carga guiada en 3 pasos (cliente, ítems y cobro) con comprobante TICKET_X y clave de idempotencia automática."
        acciones={
          <Link
            href="/pedidos"
            className="inline-flex items-center gap-1.5 border border-border-strong bg-surface px-3.5 py-2 text-xs font-semibold uppercase tracking-wider text-ink-secondary hover:text-ink"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Pedidos
          </Link>
        }
      />

      <NuevoPedidoForm />
    </div>
  );
}
