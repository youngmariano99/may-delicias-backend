import Link from "next/link";
import { Upload } from "lucide-react";
import { PageHeader } from "@/components/PageHeader";
import { InsumosPanel } from "@/components/insumos/InsumosPanel";

export default function InsumosPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="04"
        modulo="Abastecimiento"
        titulo="Insumos y Precios de Reposición"
        descripcion="Actualización rápida de costos con previsualización en vivo de productos afectados y márgenes proyectados."
        acciones={
          <Link
            href="/insumos/importar"
            className="inline-flex items-center gap-2 border border-border-strong bg-surface px-4 py-2 text-xs font-semibold uppercase tracking-wider text-ink hover:bg-surface-hover"
          >
            <Upload className="h-3.5 w-3.5" aria-hidden="true" />
            Importar Staging
          </Link>
        }
      />

      <InsumosPanel />
    </div>
  );
}
