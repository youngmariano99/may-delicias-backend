"use client";

import { useCallback, useEffect, useState } from "react";
import { Activity, RefreshCw } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import {
  normalizarErrorCliente,
  obtenerApiBaseUrl,
  verificarSaludApi,
  type ErrorAmigable,
  type HealthResponse,
} from "@/lib/api";

type EstadoSalud =
  | { tipo: "cargando" }
  | { tipo: "conectado"; datos: HealthResponse; verificadoEn: string }
  | { tipo: "error"; error: ErrorAmigable; verificadoEn: string };

function formatearHoraActual(): string {
  return new Date().toLocaleTimeString("es-AR", {
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

async function ejecutarConsultaSalud(
  signal?: AbortSignal
): Promise<EstadoSalud> {
  try {
    const datos = await verificarSaludApi(signal);
    return {
      tipo: "conectado",
      datos,
      verificadoEn: formatearHoraActual(),
    };
  } catch (error) {
    return {
      tipo: "error",
      error: normalizarErrorCliente(error),
      verificadoEn: formatearHoraActual(),
    };
  }
}

/**
 * Indicador operativo de conectividad real contra FastAPI (GET /health).
 * Cumple la directriz de /configuracion y valida el manejo de errores MD-XXXX-NNN.
 */
export function HealthStatusCard() {
  const [estado, setEstado] = useState<EstadoSalud>({ tipo: "cargando" });
  const apiUrl = obtenerApiBaseUrl();

  const consultarSalud = useCallback(async () => {
    setEstado({ tipo: "cargando" });
    const resultado = await ejecutarConsultaSalud();
    setEstado(resultado);
  }, []);

  useEffect(() => {
    let activo = true;
    const controller = new AbortController();

    void ejecutarConsultaSalud(controller.signal).then((resultado) => {
      if (activo && !controller.signal.aborted) {
        setEstado(resultado);
      }
    });

    return () => {
      activo = false;
      controller.abort();
    };
  }, []);

  const cargando = estado.tipo === "cargando";

  return (
    <section
      aria-labelledby="titulo-estado-sistema"
      className="border border-border bg-surface p-5 sm:p-6"
    >
      <div className="flex flex-col gap-4 border-b border-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-1">
          <p className="swiss-kicker">Diagnóstico en vivo · GET /health</p>
          <h2
            id="titulo-estado-sistema"
            className="flex items-center gap-2 text-base font-semibold text-ink"
          >
            <Activity className="h-4 w-4 text-accent" aria-hidden="true" />
            Estado del Sistema
          </h2>
        </div>

        <button
          type="button"
          onClick={() => void consultarSalud()}
          disabled={cargando}
          className="inline-flex items-center justify-center gap-2 bg-accent px-4 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink transition-colors hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-60"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 ${cargando ? "animate-spin" : ""}`}
            aria-hidden="true"
          />
          {cargando ? "Verificando..." : "Verificar conexión"}
        </button>
      </div>

      <div className="mt-5 space-y-4">
        {estado.tipo === "cargando" ? (
          <p className="text-sm text-ink-secondary">
            Verificando conectividad con la API y PostgreSQL...
          </p>
        ) : null}

        {estado.tipo === "conectado" ? (
          <dl className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="border border-border bg-canvas p-3.5">
              <dt className="swiss-kicker">API FastAPI</dt>
              <dd className="mt-1.5 flex items-center gap-2 text-sm font-semibold text-ink">
                <span
                  className="inline-block h-2 w-2 bg-ink"
                  aria-hidden="true"
                />
                Conectado
              </dd>
            </div>

            <div className="border border-border bg-canvas p-3.5">
              <dt className="swiss-kicker">Base de datos</dt>
              <dd className="mt-1.5 font-mono text-sm text-ink">
                {estado.datos.database}
              </dd>
            </div>

            <div className="border border-border bg-canvas p-3.5">
              <dt className="swiss-kicker">Entorno</dt>
              <dd className="mt-1.5 font-mono text-sm text-ink">
                {estado.datos.app_env}
              </dd>
            </div>

            <div className="border border-border bg-canvas p-3.5">
              <dt className="swiss-kicker">Última consulta</dt>
              <dd className="swiss-num mt-1.5 font-mono text-sm text-ink-secondary">
                {estado.verificadoEn}
              </dd>
            </div>
          </dl>
        ) : null}

        {estado.tipo === "error" ? (
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-ink-secondary">
              <span className="font-mono uppercase tracking-wider text-accent">
                Sin conexión con el servicio
              </span>
              <span className="swiss-num font-mono text-ink-muted">
                Último intento: {estado.verificadoEn}
              </span>
            </div>
            <ErrorBanner
              error={estado.error}
              onRetry={() => void consultarSalud()}
            />
          </div>
        ) : null}

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3 text-xs text-ink-muted">
          <span>Endpoint configurado (NEXT_PUBLIC_API_URL)</span>
          <code className="break-all font-mono text-ink-secondary">{apiUrl}</code>
        </div>
      </div>
    </section>
  );
}
