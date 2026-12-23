import { HealthStatusCard } from "@/components/HealthStatusCard";
import { ModuleOverviewGrid, type ModuloSeccionItem } from "@/components/ModuleOverviewGrid";
import { PageHeader } from "@/components/PageHeader";

const SECCIONES_CONFIGURACION: readonly ModuloSeccionItem[] = [
  {
    codigo: "08.1",
    titulo: "Identidad de Marca",
    detalle:
      "Nombre comercial del negocio, logotipo y horarios de apertura y cierre por día de la semana.",
    rutaReferencia: "GET /configuracion/marca · PATCH /configuracion/marca",
  },
  {
    codigo: "08.2",
    titulo: "Plantillas de WhatsApp",
    detalle:
      "Mensajes preestablecidos editables con variables dinámicas ({cliente}, {detalle}, {total}) para respuestas inmediatas.",
    rutaReferencia: "GET /plantillas-whatsapp · POST /plantillas-whatsapp/{id}/renderizar",
  },
  {
    codigo: "08.3",
    titulo: "Categorías de Productos",
    detalle:
      "Administración centralizada de categorías activas respetando la restricción ON DELETE RESTRICT.",
    rutaReferencia: "GET /categorias · POST /categorias",
  },
];

export default function ConfiguracionPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="08"
        modulo="Sistema y Marca"
        titulo="Configuración"
        descripcion="Identidad de marca, plantillas de mensajería de WhatsApp, categorías y verificación en vivo del estado del servicio."
      />

      <HealthStatusCard />

      <ModuleOverviewGrid secciones={SECCIONES_CONFIGURACION} />
    </div>
  );
}
