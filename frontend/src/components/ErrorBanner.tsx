"use client";

import { AlertTriangle, RefreshCw, X } from "lucide-react";
import type { ErrorAmigable } from "@/lib/errors";

interface ErrorBannerProps {
  error: ErrorAmigable;
  onRetry?: () => void;
  onDismiss?: () => void;
}

/**
 * Alerta inline bajo Diseño Suizo (Dark Mode WCAG AA).
 * Muestra el código MD-XXXX-NNN y el mensaje amigable sin exponer detalles técnicos.
 */
export function ErrorBanner({ error, onRetry, onDismiss }: ErrorBannerProps) {
  return (
    <div
      role="alert"
      aria-live="assertive"
      className="border border-accent/60 bg-accent-muted p-4 text-ink"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-start gap-3">
          <AlertTriangle
            className="mt-0.5 h-4 w-4 shrink-0 text-accent"
            strokeWidth={2}
            aria-hidden="true"
          />
          <div className="min-w-0 space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-block bg-accent px-1.5 py-0.5 font-mono text-[11px] font-semibold tracking-wider text-accent-ink">
                {error.codigo}
              </span>
              {error.requestId ? (
                <span className="font-mono text-[11px] text-ink-muted">
                  REF: {error.requestId}
                </span>
              ) : null}
            </div>
            <p className="text-sm leading-relaxed text-ink">{error.mensaje}</p>
          </div>
        </div>

        {onDismiss ? (
          <button
            type="button"
            onClick={onDismiss}
            aria-label="Cerrar mensaje de error"
            className="shrink-0 p-1 text-ink-secondary transition-colors hover:text-ink"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        ) : null}
      </div>

      {onRetry ? (
        <div className="mt-3 pl-7">
          <button
            type="button"
            onClick={onRetry}
            className="inline-flex items-center gap-1.5 border border-accent bg-canvas px-3 py-1.5 text-xs font-medium uppercase tracking-wider text-accent transition-colors hover:bg-accent hover:text-accent-ink"
          >
            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
            Reintentar
          </button>
        </div>
      ) : null}
    </div>
  );
}
