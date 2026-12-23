"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, Play, ShieldCheck, Upload } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import { CATALOGO_ERRORES_MD } from "@/lib/errors";
import {
  ingestarStaging,
  obtenerResumenStaging,
  procesarStaging,
  validarStaging,
  type StagingFilaInput,
  type StagingProcesarResponse,
  type StagingResumen,
} from "@/lib/operaciones-api";
import { formatearMoneda } from "@/lib/productos-api";

const EJEMPLO_CSV = [
  "INS-CARNE-01;Carne Picada Especial;9800.00;Carnicería Don Julio",
  "INS-HARINA-01;Harina 0000;1350.00;Mayorista El Trigal",
].join("\n");

function parsearLineasCsv(texto: string): StagingFilaInput[] {
  return texto
    .split(/\r?\n/)
    .map((linea) => linea.trim())
    .filter(Boolean)
    .map((linea) => {
      const partes = linea.split(/[;,\t]/).map((p) => p.trim());
      return {
        external_id_raw: partes[0] ?? null,
        nombre_raw: partes[1] ?? null,
        precio_raw: partes[2] ?? null,
        proveedor_raw: partes[3] ?? null,
      };
    });
}

export function StagingImportador() {
  const [textoLote, setTextoLote] = useState("");
  const [resumen, setResumen] = useState<StagingResumen | null>(null);
  const [resultadoUpsert, setResultadoUpsert] = useState<StagingProcesarResponse | null>(null);
  const [ocupado, setOcupado] = useState(false);
  const [error, setError] = useState<ErrorAmigable | null>(null);

  useEffect(() => {
    let activo = true;
    const controller = new AbortController();

    obtenerResumenStaging(controller.signal)
      .then((res) => {
        if (activo && !controller.signal.aborted) setResumen(res);
      })
      .catch((err) => {
        if (activo && !controller.signal.aborted) setError(normalizarErrorCliente(err));
      });

    return () => {
      activo = false;
      controller.abort();
    };
  }, []);

  async function manejarCargar() {
    setError(null);
    setResultadoUpsert(null);
    const filas = parsearLineasCsv(textoLote);
    if (filas.length === 0) {
      setError({ codigo: "MD-CORE-001", mensaje: CATALOGO_ERRORES_MD["MD-CORE-001"], requestId: null });
      return;
    }

    setOcupado(true);
    try {
      const res = await ingestarStaging(filas);
      setResumen(res);
      setTextoLote("");
    } catch (err) {
      setError(normalizarErrorCliente(err));
    } finally {
      setOcupado(false);
    }
  }

  async function manejarValidar() {
    setError(null);
    setOcupado(true);
    try {
      const res = await validarStaging();
      setResumen(res);
    } catch (err) {
      setError(normalizarErrorCliente(err));
    } finally {
      setOcupado(false);
    }
  }

  async function manejarProcesar() {
    setError(null);
    setOcupado(true);
    try {
      const res = await procesarStaging();
      setResultadoUpsert(res);
      const nuevoResumen = await obtenerResumenStaging();
      setResumen(nuevoResumen);
    } catch (err) {
      setError(normalizarErrorCliente(err));
    } finally {
      setOcupado(false);
    }
  }

  return (
    <div className="space-y-6">
      {error ? <ErrorBanner error={error} onDismiss={() => setError(null)} /> : null}

      {resultadoUpsert ? (
        <div
          role="status"
          className="flex items-start gap-3 border border-border-strong bg-surface p-4 text-sm text-ink"
        >
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-accent" aria-hidden="true" />
          <p>
            UPSERT completado: <strong>{resultadoUpsert.actualizados}</strong> actualizado(s),{" "}
            <strong>{resultadoUpsert.creados}</strong> creado(s),{" "}
            <strong>{resultadoUpsert.historial_registrado}</strong> registro(s) en historial.
          </p>
        </div>
      ) : null}

      <section className="space-y-4 border border-border bg-surface p-5">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <p className="swiss-kicker">Paso 1 · Ingesta cruda (VARCHAR)</p>
            <h2 className="mt-1 text-base font-semibold text-ink">
              Pegar lista de precios (external_id;nombre;precio;proveedor)
            </h2>
          </div>
          <button
            type="button"
            onClick={() => setTextoLote(EJEMPLO_CSV)}
            className="font-mono text-xs uppercase tracking-wider text-accent hover:text-accent-hover"
          >
            Cargar ejemplo
          </button>
        </div>

        <textarea
          rows={5}
          value={textoLote}
          onChange={(event) => setTextoLote(event.target.value)}
          disabled={ocupado}
          placeholder="INS-CARNE-01;Carne Picada Especial;9800.00;Carnicería Don Julio"
          className="w-full border border-border-strong bg-canvas p-3 font-mono text-xs text-ink placeholder:text-ink-muted focus:border-accent"
        />

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={ocupado}
            onClick={() => void manejarCargar()}
            className="inline-flex items-center gap-2 border border-border-strong bg-canvas px-4 py-2 text-xs font-semibold uppercase tracking-wider text-ink hover:border-accent hover:text-accent disabled:opacity-50"
          >
            <Upload className="h-3.5 w-3.5" aria-hidden="true" />
            Cargar a Staging
          </button>
          <button
            type="button"
            disabled={ocupado || !resumen || resumen.total_filas === 0}
            onClick={() => void manejarValidar()}
            className="inline-flex items-center gap-2 border border-border-strong bg-canvas px-4 py-2 text-xs font-semibold uppercase tracking-wider text-ink hover:border-accent hover:text-accent disabled:opacity-50"
          >
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            Validar lote
          </button>
          <button
            type="button"
            disabled={ocupado || !resumen || resumen.total_filas === 0}
            onClick={() => void manejarProcesar()}
            className="inline-flex items-center gap-2 bg-accent px-4 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink hover:bg-accent-hover disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" aria-hidden="true" />
            Procesar UPSERT
          </button>
        </div>
      </section>

      {resumen ? (
        <section className="space-y-4 border border-border bg-surface p-5">
          <dl className="grid grid-cols-3 gap-3">
            <div className="border border-border bg-canvas p-3">
              <dt className="swiss-kicker">Total lote</dt>
              <dd className="swiss-num mt-1 font-mono text-lg font-semibold text-ink">
                {resumen.total_filas}
              </dd>
            </div>
            <div className="border border-border bg-canvas p-3">
              <dt className="swiss-kicker">Válidas</dt>
              <dd className="swiss-num mt-1 font-mono text-lg font-semibold text-ink">
                {resumen.total_validas}
              </dd>
            </div>
            <div className="border border-border bg-canvas p-3">
              <dt className="swiss-kicker">Observadas</dt>
              <dd className="swiss-num mt-1 font-mono text-lg font-semibold text-accent">
                {resumen.total_observadas}
              </dd>
            </div>
          </dl>

          {resumen.filas_observadas.length > 0 ? (
            <div className="space-y-2">
              <p className="swiss-kicker text-accent">Filas con errores</p>
              <ul className="divide-y divide-border border border-accent/60 bg-canvas text-xs">
                {resumen.filas_observadas.map((fila) => (
                  <li key={fila.id} className="p-3">
                    <p className="font-mono text-ink">
                      {fila.external_id_raw ?? "Sin ID"} · {fila.nombre_raw ?? "Sin nombre"} ·{" "}
                      {fila.precio_raw ?? "Sin precio"}
                    </p>
                    <p className="mt-1 text-accent">{fila.errores.join(" | ")}</p>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          {resumen.filas_validas.length > 0 ? (
            <div className="space-y-2">
              <p className="swiss-kicker">Filas listas para UPSERT</p>
              <ul className="divide-y divide-border border border-border bg-canvas text-xs">
                {resumen.filas_validas.map((fila) => (
                  <li
                    key={fila.id}
                    className="flex flex-wrap items-center justify-between gap-2 p-3"
                  >
                    <span className="font-mono text-ink">
                      {fila.external_id_limpio} · {fila.nombre_limpio}
                    </span>
                    <span className="swiss-num font-mono font-semibold text-ink">
                      {formatearMoneda(fila.precio_decimal)}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </section>
      ) : null}
    </div>
  );
}
