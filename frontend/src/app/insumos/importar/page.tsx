import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { PageHeader } from "@/components/PageHeader";
import { StagingImportador } from "@/components/insumos/StagingImportador";

export default function ImportarInsumosPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="04.3"
        modulo="Abastecimiento · ETL"
        titulo="Importar Precios vía Staging"
        descripcion="Carga masiva controlada de listas de proveedores con validación previa y UPSERT atómico por external_id."
        acciones={
          <Link
            href="/insumos"
            className="inline-flex items-center gap-1.5 border border-border-strong bg-surface px-3.5 py-2 text-xs font-semibold uppercase tracking-wider text-ink-secondary hover:text-ink"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Insumos
          </Link>
        }
      />

      <StagingImportador />
    </div>
  );
}
