import { HealthStatusCard } from "@/components/HealthStatusCard";
import { PageHeader } from "@/components/PageHeader";
import { MarcaHorariosCard } from "@/components/configuracion/MarcaHorariosCard";
import { PlantillasWhatsappCard } from "@/components/configuracion/PlantillasWhatsappCard";

export default function ConfiguracionPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="08"
        modulo="Sistema y Marca"
        titulo="Configuración"
        descripcion="Identidad de marca, horarios de atención, plantillas editables de WhatsApp y diagnóstico en vivo del servidor."
      />

      <HealthStatusCard />
      <MarcaHorariosCard />
      <PlantillasWhatsappCard />
    </div>
  );
}
