"use client";

import { useEffect, useState } from "react";
import { Check, Copy, ExternalLink, MessageSquare, X } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import {
  renderizarPlantillaWhatsapp,
  type PlantillaRenderResponse,
  type PlantillaWhatsapp,
} from "@/lib/pedidos-api";

interface WhatsappModalProps {
  ventaId: number;
  clienteNombre: string;
  plantillas: readonly PlantillaWhatsapp[];
  onClose: () => void;
}

/**
 * Diálogo de disparo rápido de plantillas WhatsApp interpoladas ({cliente}, {detalle}, {total}).
 */
export function WhatsappModal({
  ventaId,
  clienteNombre,
  plantillas,
  onClose,
}: WhatsappModalProps) {
  const [plantillaId, setPlantillaId] = useState<string>(
    plantillas[0] ? String(plantillas[0].id) : ""
  );
  const [renderizado, setRenderizado] = useState<PlantillaRenderResponse | null>(null);
  const [cargando, setCargando] = useState(Boolean(plantillas[0]));
  const [error, setError] = useState<ErrorAmigable | null>(null);
  const [copiado, setCopiado] = useState(false);

  useEffect(() => {
    const idNum = Number(plantillaId);
    if (!Number.isInteger(idNum) || idNum <= 0) return;

    let activo = true;
    const controller = new AbortController();

    renderizarPlantillaWhatsapp(idNum, ventaId, controller.signal)
      .then((res) => {
        if (!activo || controller.signal.aborted) return;
        setRenderizado(res);
        setError(null);
      })
      .catch((err) => {
        if (!activo || controller.signal.aborted) return;
        setRenderizado(null);
        setError(normalizarErrorCliente(err));
      })
      .finally(() => {
        if (activo && !controller.signal.aborted) {
          setCargando(false);
        }
      });

    return () => {
      activo = false;
      controller.abort();
    };
  }, [plantillaId, ventaId]);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  async function copiarMensaje() {
    if (!renderizado) return;
    try {
      await navigator.clipboard.writeText(renderizado.mensaje_renderizado);
      setCopiado(true);
      setTimeout(() => setCopiado(false), 2500);
    } catch {
      setCopiado(false);
    }
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="titulo-modal-whatsapp"
      className="fixed inset-0 z-50 flex items-center justify-center bg-canvas/85 p-4"
    >
      <div className="w-full max-w-lg space-y-5 border border-border-strong bg-surface p-5 sm:p-6">
        <div className="flex items-start justify-between gap-3 border-b border-border pb-4">
          <div className="space-y-1">
            <p className="swiss-kicker">Pedido #{ventaId} · {clienteNombre}</p>
            <h2
              id="titulo-modal-whatsapp"
              className="flex items-center gap-2 text-base font-semibold text-ink"
            >
              <MessageSquare className="h-4 w-4 text-accent" aria-hidden="true" />
              Enviar mensaje por WhatsApp
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar ventana de WhatsApp"
            className="p-1 text-ink-secondary hover:text-ink"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        {plantillas.length === 0 ? (
          <p className="text-sm text-ink-secondary">
            No hay plantillas activas de WhatsApp registradas. Creá una desde Configuración.
          </p>
        ) : (
          <div className="space-y-4">
            <div className="space-y-1.5">
              <label
                htmlFor="selector-plantilla-wa"
                className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
              >
                Plantilla preestablecida
              </label>
              <select
                id="selector-plantilla-wa"
                value={plantillaId}
                onChange={(event) => {
                  setCargando(true);
                  setCopiado(false);
                  setPlantillaId(event.target.value);
                }}
                className="w-full border border-border-strong bg-canvas px-3 py-2.5 text-sm text-ink focus:border-accent"
              >
                {plantillas.map((p) => (
                  <option key={p.id} value={String(p.id)}>
                    {p.nombre} ({p.evento})
                  </option>
                ))}
              </select>
            </div>

            {error ? <ErrorBanner error={error} /> : null}

            <div className="space-y-1.5">
              <p className="swiss-kicker">Vista previa interpolada</p>
              <div className="min-h-24 whitespace-pre-wrap border border-border bg-canvas p-3.5 text-sm leading-relaxed text-ink">
                {cargando
                  ? "Generando mensaje con datos del pedido..."
                  : renderizado?.mensaje_renderizado ?? "Sin contenido disponible."}
              </div>
            </div>

            <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
              <button
                type="button"
                onClick={() => void copiarMensaje()}
                disabled={!renderizado || cargando}
                className="inline-flex items-center justify-center gap-2 border border-border-strong bg-canvas px-4 py-2.5 text-xs font-semibold uppercase tracking-wider text-ink transition-colors hover:bg-surface-hover disabled:opacity-50"
              >
                {copiado ? (
                  <>
                    <Check className="h-3.5 w-3.5 text-accent" aria-hidden="true" />
                    Copiado
                  </>
                ) : (
                  <>
                    <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                    Copiar texto
                  </>
                )}
              </button>

              {renderizado ? (
                <a
                  href={renderizado.whatsapp_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center justify-center gap-2 bg-accent px-4 py-2.5 text-xs font-semibold uppercase tracking-wider text-accent-ink transition-colors hover:bg-accent-hover"
                >
                  Abrir WhatsApp
                  <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                </a>
              ) : null}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
