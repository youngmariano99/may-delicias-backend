import { PageHeader } from "@/components/PageHeader";
import { ComprasPanel } from "@/components/compras/ComprasPanel";

export default function ComprasPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="06"
        modulo="Egresos"
        titulo="Compras de Insumos"
        descripcion="Registro Append-Only de compras con vínculo opcional al historial cronológico de precios de insumos."
      />
      <ComprasPanel />
    </div>
  );
}
