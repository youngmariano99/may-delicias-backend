import { ModuleOverviewGrid, type ModuloSeccionItem } from "@/components/ModuleOverviewGrid";
import { PageHeader } from "@/components/PageHeader";

const SECCIONES_PROVEEDORES: readonly ModuloSeccionItem[] = [
  {
    codigo: "05.1",
    titulo: "Directorio de Proveedores",
    detalle:
      "Listado de proveedores activos con nombre comercial, contacto directo, rubro principal y notas operativas.",
    rutaReferencia: "GET /proveedores · DELETE /proveedores/{id}",
  },
  {
    codigo: "05.2",
    titulo: "Alta Rápida",
    detalle:
      "Registro directo de nuevos proveedores para vincularlos a insumos, listas de precios y egresos de compras.",
    rutaReferencia: "/proveedores/nuevo · POST /proveedores",
  },
  {
    codigo: "05.3",
    titulo: "Historial Cronológico de Precios",
    detalle:
      "Evolución histórica de precios por insumo y compras asociadas para comparar variaciones entre proveedores.",
    rutaReferencia: "/proveedores/[id] · GET /proveedores/{id}/historial-precios",
  },
];

export default function ProveedoresPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="05"
        modulo="Abastecimiento"
        titulo="Proveedores e Historial de Precios"
        descripcion="Directorio de abastecimiento con trazabilidad histórica de precios de reposición por insumo."
      />
      <ModuleOverviewGrid secciones={SECCIONES_PROVEEDORES} />
    </div>
  );
}
