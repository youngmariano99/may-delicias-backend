import { ModuleOverviewGrid, type ModuloSeccionItem } from "@/components/ModuleOverviewGrid";
import { PageHeader } from "@/components/PageHeader";

const SECCIONES_COMPRAS: readonly ModuloSeccionItem[] = [
  {
    codigo: "06.1",
    titulo: "Historial de Compras",
    detalle:
      "Registro inmutable (Append-Only) de compras de insumos filtrable por rango de fechas, proveedor y medio de pago.",
    rutaReferencia: "GET /compras",
  },
  {
    codigo: "06.2",
    titulo: "Registro Simple de Egreso",
    detalle:
      "Carga ágil con fecha, proveedor, descripción, monto total y vínculo opcional para actualizar el precio de un insumo.",
    rutaReferencia: "/compras/nueva · POST /compras",
  },
];

export default function ComprasPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="06"
        modulo="Egresos"
        titulo="Compras de Insumos"
        descripcion="Control simple de egresos por abastecimiento para contrastar contra ventas cobradas en el tablero financiero."
      />
      <ModuleOverviewGrid secciones={SECCIONES_COMPRAS} />
    </div>
  );
}
