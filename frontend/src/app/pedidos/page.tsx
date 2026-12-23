import { ModuleOverviewGrid, type ModuloSeccionItem } from "@/components/ModuleOverviewGrid";
import { PageHeader } from "@/components/PageHeader";

const SECCIONES_PEDIDOS: readonly ModuloSeccionItem[] = [
  {
    codigo: "02.1",
    titulo: "Listado Activo",
    detalle:
      "Filtros por estado de pedido (Pendiente, Entregado, Cancelado), estado de pago y disparo rápido de plantillas de WhatsApp.",
    rutaReferencia: "GET /ventas · PATCH /ventas/{id}/estado",
  },
  {
    codigo: "02.2",
    titulo: "Carga Rápida en 3 Pasos",
    detalle:
      "Selección de cliente registrado u ocasional, ítems, seña, medio de pago e idempotencia automática mediante UUID.",
    rutaReferencia: "/pedidos/nuevo · POST /ventas",
  },
  {
    codigo: "02.3",
    titulo: "Detalle e Inmutabilidad",
    detalle:
      "Visualización de precio y costo unitario congelados históricamente y emisión de notas de crédito para anulaciones.",
    rutaReferencia: "/pedidos/[id] · POST /notas-credito",
  },
];

export default function PedidosPage() {
  return (
    <div className="space-y-8">
      <PageHeader
        codigo="02"
        modulo="Cuaderno Digital"
        titulo="Pedidos y Ventas"
        descripcion="Registro ágil de pedidos con comprobante TICKET_X, seguimiento independiente de entrega y cobro, y trazabilidad contable."
      />
      <ModuleOverviewGrid secciones={SECCIONES_PEDIDOS} />
    </div>
  );
}
