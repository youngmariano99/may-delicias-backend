import Link from "next/link";
import { Suspense } from "react";
import { Plus } from "lucide-react";
import { PageHeader } from "@/components/PageHeader";
import { ProductosCatalogo } from "@/components/productos/ProductosCatalogo";

export default function ProductosPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="03"
        modulo="Catálogo y Costeo"
        titulo="Productos y Recetas Progresivas"
        descripcion="Administración del catálogo comercial con costeo vigente, margen porcentual y alta continua sin retroceso."
        acciones={
          <Link
            href="/productos/nuevo"
            className="inline-flex items-center gap-2 bg-accent px-4 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink transition-colors hover:bg-accent-hover"
          >
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            Nuevo Producto
          </Link>
        }
      />

      <Suspense
        fallback={
          <p className="border border-border bg-surface p-6 text-sm text-ink-secondary">
            Cargando catálogo de productos...
          </p>
        }
      >
        <ProductosCatalogo />
      </Suspense>
    </div>
  );
}
