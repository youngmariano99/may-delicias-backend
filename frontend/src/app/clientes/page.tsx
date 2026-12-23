import { ModuleOverviewGrid, type ModuloSeccionItem } from "@/components/ModuleOverviewGrid";
import { PageHeader } from "@/components/PageHeader";

const SECCIONES_CLIENTES: readonly ModuloSeccionItem[] = [
  {
    codigo: "07.1",
    titulo: "Buscador Rápido",
    detalle:
      "Búsqueda instantánea por nombre o número de WhatsApp sobre clientes activos con paginación controlada.",
    rutaReferencia: "GET /clientes?q=",
  },
  {
    codigo: "07.2",
    titulo: "Alta y Edición de Clientes",
    detalle:
      "Gestión ágil de datos de contacto, notas de entrega y seguimiento de señas o saldos pendientes.",
    rutaReferencia: "POST /clientes · PATCH /clientes/{id}",
  },
];

export default function ClientesPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="07"
        modulo="Directorio Comercial"
        titulo="Clientes"
        descripcion="Agenda de clientes frecuentes para agilizar la carga de pedidos y el contacto directo por WhatsApp."
      />
      <ModuleOverviewGrid secciones={SECCIONES_CLIENTES} />
    </div>
  );
}
