import { ModuleOverviewGrid, type ModuloSeccionItem } from "@/components/ModuleOverviewGrid";
import { PageHeader } from "@/components/PageHeader";

const SECCIONES_INSUMOS: readonly ModuloSeccionItem[] = [
  {
    codigo: "04.1",
    titulo: "Listado de Materias Primas",
    detalle:
      "Unidad de medida, proveedor habitual, costo de reposición vigente y fecha de última actualización.",
    rutaReferencia: "GET /insumos · PATCH /insumos/{id}",
  },
  {
    codigo: "04.2",
    titulo: "Edición Rápida e Impacto",
    detalle:
      "Previsualización en vivo de los productos afectados y sus nuevos márgenes antes de confirmar un cambio de costo.",
    rutaReferencia: "GET /insumos/{id}/productos-afectados",
  },
  {
    codigo: "04.3",
    titulo: "Importación Masiva vía Staging",
    detalle:
      "Carga controlada de listas de precios de proveedores con validación previa y UPSERT por external_id.",
    rutaReferencia: "/insumos/importar · /insumos/staging",
  },
];

export default function InsumosPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="04"
        modulo="Abastecimiento"
        titulo="Insumos y Precios de Reposición"
        descripcion="Control de costos de materias primas con historial cronológico automático y recálculo inmediato de recetas vinculadas."
      />
      <ModuleOverviewGrid secciones={SECCIONES_INSUMOS} />
    </div>
  );
}
