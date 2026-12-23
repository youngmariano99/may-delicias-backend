"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Pencil, Plus, Search } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { InsumoPrecioModal } from "@/components/insumos/InsumoPrecioModal";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import { CATALOGO_ERRORES_MD } from "@/lib/errors";
import {
  crearInsumo,
  listarProveedores,
  type Proveedor,
} from "@/lib/operaciones-api";
import { formatearFechaHora } from "@/lib/pedidos-api";
import {
  esNumeroDecimalValido,
  formatearMoneda,
  listarInsumos,
  normalizarDecimalEntrada,
  type Insumo,
} from "@/lib/productos-api";

export function InsumosPanel() {
  const [insumos, setInsumos] = useState<Insumo[]>([]);
  const [proveedores, setProveedores] = useState<Proveedor[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<ErrorAmigable | null>(null);
  const [busqueda, setBusqueda] = useState("");
  const [editandoInsumo, setEditandoInsumo] = useState<Insumo | null>(null);

  const [mostrarAlta, setMostrarAlta] = useState(false);
  const [nombre, setNombre] = useState("");
  const [unidad, setUnidad] = useState("kg");
  const [costo, setCosto] = useState("");
  const [proveedorId, setProveedorId] = useState("");
  const [creando, setCreando] = useState(false);

  useEffect(() => {
    let activo = true;
    const controller = new AbortController();

    Promise.all([listarInsumos(controller.signal), listarProveedores(controller.signal)])
      .then(([listaInsumos, listaProveedores]) => {
        if (!activo || controller.signal.aborted) return;
        setInsumos(listaInsumos);
        setProveedores(listaProveedores);
        setError(null);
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

  async function manejarCrear(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (!nombre.trim() || !unidad.trim() || !esNumeroDecimalValido(costo)) {
      setError({ codigo: "MD-CORE-001", mensaje: CATALOGO_ERRORES_MD["MD-CORE-001"], requestId: null });
      return;
    }

    setCreando(true);
    try {
      const nuevo = await crearInsumo({
        nombre: nombre.trim(),
        unidad_medida: unidad.trim(),
        costo_reposicion: normalizarDecimalEntrada(costo),
        proveedor_habitual_id: proveedorId ? Number(proveedorId) : null,
      });
      setInsumos((prev) => [nuevo, ...prev]);
      setNombre("");
      setCosto("");
      setProveedorId("");
      setMostrarAlta(false);
    } catch (err) {
      setError(normalizarErrorCliente(err));
    } finally {
      setCreando(false);
    }
  }

  const proveedoresPorId = new Map(proveedores.map((p) => [p.id, p.nombre]));
  const termino = busqueda.trim().toLowerCase();
  const filtrados = insumos.filter((ins) =>
    !termino ? true : ins.nombre.toLowerCase().includes(termino)
  );

  return (
    <div className="space-y-6">
      {error ? <ErrorBanner error={error} onDismiss={() => setError(null)} /> : null}

      <div className="flex flex-col gap-3 border border-border bg-surface p-4 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Search
            className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-ink-muted"
            aria-hidden="true"
          />
          <input
            type="search"
            value={busqueda}
            onChange={(event) => setBusqueda(event.target.value)}
            placeholder="Buscar insumo..."
            aria-label="Buscar insumo"
            className="w-full border border-border-strong bg-canvas py-2 pr-3 pl-9 text-sm text-ink placeholder:text-ink-muted focus:border-accent"
          />
        </div>
        <button
          type="button"
          onClick={() => setMostrarAlta((prev) => !prev)}
          className="inline-flex items-center justify-center gap-1.5 border border-accent bg-canvas px-4 py-2 text-xs font-semibold uppercase tracking-wider text-accent hover:bg-accent hover:text-accent-ink"
        >
          <Plus className="h-3.5 w-3.5" aria-hidden="true" />
          {mostrarAlta ? "Cerrar alta" : "Nuevo insumo"}
        </button>
      </div>

      {mostrarAlta ? (
        <form
          onSubmit={(event) => void manejarCrear(event)}
          noValidate
          className="grid grid-cols-1 gap-3 border border-border-strong bg-surface p-4 sm:grid-cols-12"
        >
          <input
            type="text"
            value={nombre}
            onChange={(event) => setNombre(event.target.value)}
            placeholder="Nombre del insumo *"
            aria-label="Nombre del insumo"
            className="border border-border bg-canvas px-3 py-2 text-sm text-ink sm:col-span-4"
          />
          <select
            value={unidad}
            onChange={(event) => setUnidad(event.target.value)}
            aria-label="Unidad de medida"
            className="border border-border bg-canvas px-3 py-2 text-sm text-ink sm:col-span-2"
          >
            <option value="kg">kg</option>
            <option value="g">g</option>
            <option value="l">l</option>
            <option value="ml">ml</option>
            <option value="unidad">unidad</option>
          </select>
          <input
            type="text"
            inputMode="decimal"
            value={costo}
            onChange={(event) => setCosto(event.target.value)}
            placeholder="Costo *"
            aria-label="Costo de reposición"
            className="swiss-num border border-border bg-canvas px-3 py-2 font-mono text-sm text-ink sm:col-span-2"
          />
          <select
            value={proveedorId}
            onChange={(event) => setProveedorId(event.target.value)}
            aria-label="Proveedor habitual"
            className="border border-border bg-canvas px-3 py-2 text-sm text-ink sm:col-span-2"
          >
            <option value="">Sin proveedor</option>
            {proveedores.map((p) => (
              <option key={p.id} value={String(p.id)}>
                {p.nombre}
              </option>
            ))}
          </select>
          <button
            type="submit"
            disabled={creando}
            className="bg-accent px-3 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink hover:bg-accent-hover disabled:opacity-60 sm:col-span-2"
          >
            {creando ? "..." : "Guardar"}
          </button>
        </form>
      ) : null}

      {cargando ? (
        <p className="border border-border bg-surface p-6 text-sm text-ink-secondary">
          Cargando insumos...
        </p>
      ) : filtrados.length === 0 ? (
        <p className="border border-border bg-surface p-6 text-sm text-ink-muted">
          No se encontraron insumos activos.
        </p>
      ) : (
        <>
          <ul className="space-y-3 md:hidden">
            {filtrados.map((ins) => (
              <li key={ins.id} className="space-y-3 border border-border bg-surface p-4">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="truncate text-base font-semibold text-ink">{ins.nombre}</p>
                    <p className="font-mono text-xs text-ink-muted">
                      {ins.unidad_medida} ·{" "}
                      {ins.proveedor_habitual_id
                        ? proveedoresPorId.get(ins.proveedor_habitual_id) ?? "Proveedor"
                        : "Sin proveedor"}
                    </p>
                  </div>
                  <span className="swiss-num shrink-0 font-mono text-sm font-semibold text-ink">
                    {formatearMoneda(ins.costo_reposicion)}
                  </span>
                </div>
                <div className="flex items-center justify-between border-t border-border pt-3">
                  <span className="font-mono text-[11px] text-ink-muted">
                    {formatearFechaHora(ins.actualizado_en)}
                  </span>
                  <button
                    type="button"
                    onClick={() => setEditandoInsumo(ins)}
                    className="inline-flex items-center gap-1.5 border border-accent bg-canvas px-3 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-accent hover:bg-accent hover:text-accent-ink"
                  >
                    <Pencil className="h-3 w-3" aria-hidden="true" />
                    Editar precio
                  </button>
                </div>
              </li>
            ))}
          </ul>

          <div className="hidden overflow-x-auto border border-border bg-surface md:block">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-border bg-canvas font-mono text-[11px] uppercase tracking-wider text-ink-muted">
                  <th className="px-4 py-3">Insumo</th>
                  <th className="px-4 py-3">Unidad</th>
                  <th className="px-4 py-3">Proveedor habitual</th>
                  <th className="px-4 py-3 text-right">Costo vigente</th>
                  <th className="px-4 py-3 text-right">Acción</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {filtrados.map((ins) => (
                  <tr key={ins.id} className="hover:bg-surface-hover">
                    <td className="px-4 py-3">
                      <p className="font-medium text-ink">{ins.nombre}</p>
                      {ins.external_id ? (
                        <p className="font-mono text-[11px] text-ink-muted">{ins.external_id}</p>
                      ) : null}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-ink-secondary">
                      {ins.unidad_medida}
                    </td>
                    <td className="px-4 py-3 text-ink-secondary">
                      {ins.proveedor_habitual_id
                        ? proveedoresPorId.get(ins.proveedor_habitual_id) ?? "—"
                        : "—"}
                    </td>
                    <td className="swiss-num px-4 py-3 text-right font-mono font-semibold text-ink">
                      {formatearMoneda(ins.costo_reposicion)}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => setEditandoInsumo(ins)}
                        className="inline-flex items-center gap-1.5 border border-accent bg-canvas px-3 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-accent hover:bg-accent hover:text-accent-ink"
                      >
                        <Pencil className="h-3 w-3" aria-hidden="true" />
                        Editar precio
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {editandoInsumo ? (
        <InsumoPrecioModal
          insumo={editandoInsumo}
          onClose={() => setEditandoInsumo(null)}
          onActualizado={(actualizado) => {
            setInsumos((prev) => prev.map((i) => (i.id === actualizado.id ? actualizado : i)));
            setEditandoInsumo(null);
          }}
        />
      ) : null}
    </div>
  );
}
