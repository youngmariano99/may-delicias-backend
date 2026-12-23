import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { PageHeader } from "@/components/PageHeader";
import { NuevoProductoForm } from "@/components/productos/NuevoProductoForm";

export default function NuevoProductoPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="03.2"
        modulo="Catálogo y Recetas"
        titulo="Nuevo Producto"
        descripcion="Alta unificada en una sola pantalla: creá categorías inline, configurá control de stock opcional y sumá una receta progresiva sin perder el contexto."
        acciones={
          <Link
            href="/productos"
            className="inline-flex items-center gap-1.5 border border-border-strong bg-surface px-3.5 py-2 text-xs font-semibold uppercase tracking-wider text-ink-secondary transition-colors hover:bg-surface-hover hover:text-ink"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Catálogo
          </Link>
        }
      />

      <NuevoProductoForm />
    </div>
  );
}
