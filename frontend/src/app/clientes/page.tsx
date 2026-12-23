import { PageHeader } from "@/components/PageHeader";
import { ClientesPanel } from "@/components/clientes/ClientesPanel";

export default function ClientesPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="07"
        modulo="Directorio Comercial"
        titulo="Clientes"
        descripcion="Búsqueda rápida por nombre o WhatsApp, alta/edición inline y desactivación lógica sin alterar ventas históricas."
      />
      <ClientesPanel />
    </div>
  );
}
