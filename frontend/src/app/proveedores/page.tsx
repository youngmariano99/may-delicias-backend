import { PageHeader } from "@/components/PageHeader";
import { ProveedoresPanel } from "@/components/proveedores/ProveedoresPanel";

export default function ProveedoresPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="05"
        modulo="Abastecimiento"
        titulo="Proveedores e Historial de Precios"
        descripcion="Directorio de abastecimiento con consulta cronológica de precios por insumo y compras asociadas."
      />
      <ProveedoresPanel />
    </div>
  );
}
