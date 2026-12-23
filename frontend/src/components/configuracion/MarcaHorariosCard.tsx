"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Check, Save } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import {
  actualizarConfiguracionMarca,
  obtenerConfiguracionMarca,
  type DiaSemana,
  type HorarioDia,
} from "@/lib/operaciones-api";

const DIAS: readonly { clave: DiaSemana; etiqueta: string }[] = [
  { clave: "lunes", etiqueta: "Lunes" },
  { clave: "martes", etiqueta: "Martes" },
  { clave: "miercoles", etiqueta: "Miércoles" },
  { clave: "jueves", etiqueta: "Jueves" },
  { clave: "viernes", etiqueta: "Viernes" },
  { clave: "sabado", etiqueta: "Sábado" },
  { clave: "domingo", etiqueta: "Domingo" },
];

export function MarcaHorariosCard() {
  const [nombreNegocio, setNombreNegocio] = useState("");
  const [logoUrl, setLogoUrl] = useState("");
  const [horarios, setHorarios] = useState<Partial<Record<DiaSemana, HorarioDia>>>({});
  const [cargando, setCargando] = useState(true);
  const [guardando, setGuardando] = useState(false);
  const [guardadoOk, setGuardadoOk] = useState(false);
  const [error, setError] = useState<ErrorAmigable | null>(null);

  useEffect(() => {
    let activo = true;
    const controller = new AbortController();

    obtenerConfiguracionMarca(controller.signal)
      .then((marca) => {
        if (!activo || controller.signal.aborted) return;
        setNombreNegocio(marca.nombre_negocio);
        setLogoUrl(marca.logo_url ?? "");
        setHorarios(marca.horarios ?? {});
      })
      .catch((err) => {
        if (!activo || controller.signal.aborted) return;
        setError(normalizarErrorCliente(err));
      })
      .finally(() => {
        if (activo && !controller.signal.aborted) setCargando(false);
      });

    return () => {
      activo = false;
      controller.abort();
    };
  }, []);

  function actualizarDia(dia: DiaSemana, cambios: Partial<HorarioDia>) {
    setGuardadoOk(false);
    setHorarios((prev) => {
      const actual = prev[dia] ?? { abierto: false, apertura: "09:00", cierre: "18:00" };
      const actualizado: HorarioDia = { ...actual, ...cambios };
      if (actualizado.abierto && !actualizado.apertura) actualizado.apertura = "09:00";
      if (actualizado.abierto && !actualizado.cierre) actualizado.cierre = "18:00";
      return { ...prev, [dia]: actualizado };
    });
  }

  async function manejarGuardar(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setGuardadoOk(false);
    setGuardando(true);

    try {
      const horariosSanitizados: Partial<Record<DiaSemana, HorarioDia>> = {};
      for (const { clave } of DIAS) {
        const h = horarios[clave] ?? { abierto: false };
        horariosSanitizados[clave] = h.abierto
          ? { abierto: true, apertura: h.apertura ?? "09:00", cierre: h.cierre ?? "18:00" }
          : { abierto: false };
      }

      const actualizada = await actualizarConfiguracionMarca({
        nombre_negocio: nombreNegocio.trim(),
        logo_url: logoUrl.trim() || null,
        horarios: horariosSanitizados,
      });
      setNombreNegocio(actualizada.nombre_negocio);
      setLogoUrl(actualizada.logo_url ?? "");
      setHorarios(actualizada.horarios ?? {});
      setGuardadoOk(true);
    } catch (err) {
      setError(normalizarErrorCliente(err));
    } finally {
      setGuardando(false);
    }
  }

  return (
    <section
      aria-labelledby="titulo-identidad-marca"
      className="space-y-5 border border-border bg-surface p-5 sm:p-6"
    >
      <div className="border-b border-border pb-4">
        <p className="swiss-kicker">Registro único id=1 · PATCH /configuracion/marca</p>
        <h2 id="titulo-identidad-marca" className="mt-1 text-base font-semibold text-ink">
          Identidad de Marca y Horarios
        </h2>
      </div>

      {error ? <ErrorBanner error={error} onDismiss={() => setError(null)} /> : null}

      {cargando ? (
        <p className="text-sm text-ink-secondary">Cargando configuración de marca...</p>
      ) : (
        <form onSubmit={(event) => void manejarGuardar(event)} noValidate className="space-y-5">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <label htmlFor="marca-nombre" className="swiss-kicker block">
                Nombre del negocio
              </label>
              <input
                id="marca-nombre"
                type="text"
                value={nombreNegocio}
                onChange={(event) => setNombreNegocio(event.target.value)}
                className="w-full border border-border-strong bg-canvas px-3 py-2 text-sm text-ink"
              />
            </div>
            <div className="space-y-1.5">
              <label htmlFor="marca-logo" className="swiss-kicker block">
                URL o ruta del logo
              </label>
              <input
                id="marca-logo"
                type="text"
                value={logoUrl}
                onChange={(event) => setLogoUrl(event.target.value)}
                placeholder="/assets/logo-may-delicias.png"
                className="w-full border border-border-strong bg-canvas px-3 py-2 font-mono text-sm text-ink"
              />
            </div>
          </div>

          <div className="space-y-2">
            <p className="swiss-kicker">Horarios semanales (apertura &lt; cierre)</p>
            <ul className="divide-y divide-border border border-border bg-canvas">
              {DIAS.map(({ clave, etiqueta }) => {
                const dia = horarios[clave] ?? { abierto: false };
                return (
                  <li
                    key={clave}
                    className="flex flex-col gap-2 p-3 sm:flex-row sm:items-center sm:justify-between"
                  >
                    <label className="inline-flex items-center gap-2.5 text-sm text-ink">
                      <input
                        type="checkbox"
                        checked={Boolean(dia.abierto)}
                        onChange={(event) => actualizarDia(clave, { abierto: event.target.checked })}
                        className="accent-accent"
                      />
                      <span className="w-24 font-medium">{etiqueta}</span>
                    </label>

                    {dia.abierto ? (
                      <div className="flex items-center gap-2 font-mono text-xs">
                        <input
                          type="time"
                          aria-label={`Apertura ${etiqueta}`}
                          value={dia.apertura ?? "09:00"}
                          onChange={(event) => actualizarDia(clave, { apertura: event.target.value })}
                          className="border border-border bg-surface px-2 py-1 text-ink"
                        />
                        <span className="text-ink-muted">a</span>
                        <input
                          type="time"
                          aria-label={`Cierre ${etiqueta}`}
                          value={dia.cierre ?? "18:00"}
                          onChange={(event) => actualizarDia(clave, { cierre: event.target.value })}
                          className="border border-border bg-surface px-2 py-1 text-ink"
                        />
                      </div>
                    ) : (
                      <span className="font-mono text-xs uppercase text-ink-muted">Cerrado</span>
                    )}
                  </li>
                );
              })}
            </ul>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            {guardadoOk ? (
              <span role="status" className="inline-flex items-center gap-1.5 text-xs text-accent">
                <Check className="h-3.5 w-3.5" aria-hidden="true" />
                Identidad y horarios actualizados.
              </span>
            ) : (
              <span />
            )}
            <button
              type="submit"
              disabled={guardando}
              className="inline-flex items-center gap-2 bg-accent px-5 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink hover:bg-accent-hover disabled:opacity-60"
            >
              <Save className="h-3.5 w-3.5" aria-hidden="true" />
              {guardando ? "Guardando..." : "Guardar Marca"}
            </button>
          </div>
        </form>
      )}
    </section>
  );
}
