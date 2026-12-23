"use client";

import { useEffect, useState, type FormEvent } from "react";
import { History, Plus, Trash2 } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import { CATALOGO_ERRORES_MD } from "@/lib/errors";
import {
  crearProveedor,
  eliminarProveedor,
  listarHistorialProveedor,
  listarProveedores,
  type HistorialPrecioInsumo,
  type Proveedor,
} from "@/lib/operaciones-api";
import { formatearFechaHora } from "@/lib/pedidos-api";
import { formatearMoneda } from "@/lib/productos-api";

export function ProveedoresPanel() {
  const [proveedores, setProveedores] = useState<Proveedor[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<ErrorAmigable | null>(null);

  const [mostrarAlta, setMostrarAlta] = useState(false);
  const [nombre, setNombre] = useState("");
  const [contacto, setContacto] = useState("");
  const [rubro, setRubro] = useState("");
  const [notas, setNotas] = useState("");
  const [guardando, setGuardando] = useState(false);

  const [confirmandoBajaId, setConfirmandoBajaId] = useState<number | null>(null);
  const [proveedorHistorial, setProveedorHistorial] = useState<Proveedor | null>(null);
  const [historial, setHistorial] = useState<HistorialPrecioInsumo[]>([]);
  const [cargandoHistorial, setCargandoHistorial] = useState(false);

  useEffect(() => {
    let activo = true;
    const controller = new AbortController();

    listarProveedores(controller.signal)
      .then((lista) => {
        if (activo && !controller.signal.aborted) setProveedores(lista);
      })
      .catch((err) => {
        if (activo && !controller.signal.aborted) setError(normalizarErrorCliente(err));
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
    if (!nombre.trim()) {
      setError({ codigo: "MD-CORE-001", mensaje: CATALOGO_ERRORES_MD["MD-CORE-001"], requestId: null });
      return;
    }

    setGuardando(true);
    try {
      const nuevo = await crearProveedor({
        nombre: nombre.trim(),
        contacto: contacto.trim() || null,
        rubro: rubro.trim() || null,
        notas: notas.trim() || null,
      });
      setProveedores((prev) => [nuevo, ...prev]);
      setNombre("");
      setContacto("");
      setRubro("");
      setNotas("");
      setMostrarAlta(false);
    } catch (err) {
      setError(normalizarErrorCliente(err));
    } finally {
      setGuardando(false);
    }
  }

  async function manejarBaja(id: number) {
    setError(null);
    try {
      await eliminarProveedor(id);
      setProveedores((prev) => prev.filter((p) => p.id !== id));
      if (proveedorHistorial?.id === id) setProveedorHistorial(null);
      setConfirmandoBajaId(null);
    } catch (err) {
      setError(normalizarErrorCliente(err));
    }
  }

  async function verHistorial(prov: Proveedor) {
    setProveedorHistorial(prov);
    setCargandoHistorial(true);
    setError(null);
    try {
      const lista = await listarHistorialProveedor(prov.id);
      setHistorial(lista);
    } catch (err) {
      setError(normalizarErrorCliente(err));
      setHistorial([]);
    } finally {
      setCargandoHistorial(false);
    }
  }

  return (
    <div className="space-y-6">
      {error ? <ErrorBanner error={error} onDismiss={() => setError(null)} /> : null}

      <div className="flex justify-end">
        <button
          type="button"
          onClick={() => setMostrarAlta((prev) => !prev)}
          className="inline-flex items-center gap-2 bg-accent px-4 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink hover:bg-accent-hover"
        >
          <Plus className="h-3.5 w-3.5" aria-hidden="true" />
          {mostrarAlta ? "Cerrar formulario" : "Nuevo Proveedor"}
        </button>
      </div>

      {mostrarAlta ? (
        <form
          onSubmit={(event) => void manejarCrear(event)}
          noValidate
          className="grid grid-cols-1 gap-3 border border-border-strong bg-surface p-4 sm:grid-cols-2"
        >
          <input
            type="text"
            value={nombre}
            onChange={(event) => setNombre(event.target.value)}
            placeholder="Nombre o razón social *"
            aria-label="Nombre del proveedor"
            className="border border-border bg-canvas px-3 py-2 text-sm text-ink"
          />
          <input
            type="text"
            value={rubro}
            onChange={(event) => setRubro(event.target.value)}
            placeholder="Rubro (Carnicería, Mayorista...)"
            aria-label="Rubro"
            className="border border-border bg-canvas px-3 py-2 text-sm text-ink"
          />
          <input
            type="text"
            value={contacto}
            onChange={(event) => setContacto(event.target.value)}
            placeholder="Teléfono / WhatsApp / Email"
            aria-label="Contacto"
            className="border border-border bg-canvas px-3 py-2 text-sm text-ink"
          />
          <input
            type="text"
            value={notas}
            onChange={(event) => setNotas(event.target.value)}
            placeholder="Notas o días de entrega"
            aria-label="Notas"
            className="border border-border bg-canvas px-3 py-2 text-sm text-ink"
          />
          <div className="sm:col-span-2 flex justify-end">
            <button
              type="submit"
              disabled={guardando}
              className="bg-accent px-5 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink hover:bg-accent-hover disabled:opacity-60"
            >
              {guardando ? "Guardando..." : "Guardar Proveedor"}
            </button>
          </div>
        </form>
      ) : null}

      {cargando ? (
        <p className="border border-border bg-surface p-6 text-sm text-ink-secondary">
          Cargando proveedores...
        </p>
      ) : proveedores.length === 0 ? (
        <p className="border border-border bg-surface p-6 text-sm text-ink-muted">
          No hay proveedores activos registrados.
        </p>
      ) : (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {proveedores.map((prov) => {
            const seleccionado = proveedorHistorial?.id === prov.id;
            return (
              <article
                key={prov.id}
                className={`space-y-3 border p-4 ${
                  seleccionado ? "border-accent bg-surface" : "border-border bg-surface"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
                      {prov.rubro ?? "Sin rubro"}
                    </p>
                    <h2 className="truncate text-base font-semibold text-ink">{prov.nombre}</h2>
                    {prov.contacto ? (
                      <p className="mt-0.5 text-xs text-ink-secondary">{prov.contacto}</p>
                    ) : null}
                  </div>
                </div>

                {prov.notas ? <p className="text-xs text-ink-muted">{prov.notas}</p> : null}

                <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3">
                  <button
                    type="button"
                    onClick={() => void verHistorial(prov)}
                    className="inline-flex items-center gap-1.5 border border-accent bg-canvas px-3 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-accent hover:bg-accent hover:text-accent-ink"
                  >
                    <History className="h-3.5 w-3.5" aria-hidden="true" />
                    Historial precios
                  </button>

                  {confirmandoBajaId === prov.id ? (
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => void manejarBaja(prov.id)}
                        className="bg-accent px-2.5 py-1 text-[11px] font-semibold uppercase text-accent-ink"
                      >
                        Confirmar baja
                      </button>
                      <button
                        type="button"
                        onClick={() => setConfirmandoBajaId(null)}
                        className="border border-border px-2 py-1 text-[11px] text-ink-secondary"
                      >
                        No
                      </button>
                    </div>
                  ) : (
                    <button
                      type="button"
                      onClick={() => setConfirmandoBajaId(prov.id)}
                      aria-label={`Desactivar ${prov.nombre}`}
                      className="p-1.5 text-ink-muted hover:text-accent"
                    >
                      <Trash2 className="h-4 w-4" aria-hidden="true" />
                    </button>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      )}

      {proveedorHistorial ? (
        <section className="space-y-4 border border-border-strong bg-surface p-5">
          <div className="border-b border-border pb-3">
            <p className="swiss-kicker">Historial cronológico de precios</p>
            <h3 className="mt-1 text-base font-semibold text-ink">
              {proveedorHistorial.nombre}
            </h3>
          </div>

          {cargandoHistorial ? (
            <p className="text-sm text-ink-secondary">Cargando historial...</p>
          ) : historial.length === 0 ? (
            <p className="text-sm text-ink-muted">
              Este proveedor aún no registra variaciones de precios de insumos.
            </p>
          ) : (
            <ul className="divide-y divide-border border border-border bg-canvas">
              {historial.map((h) => (
                <li
                  key={h.id}
                  className="flex flex-col gap-1 p-3.5 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div>
                    <p className="text-sm font-medium text-ink">
                      {h.insumo_nombre ?? `Insumo #${h.insumo_id}`}{" "}
                      {h.insumo_unidad_medida ? (
                        <span className="font-mono text-xs text-ink-muted">
                          ({h.insumo_unidad_medida})
                        </span>
                      ) : null}
                    </p>
                    <p className="font-mono text-[11px] text-ink-muted">
                      {formatearFechaHora(h.registrado_en)}
                      {h.compra_descripcion ? ` · ${h.compra_descripcion}` : ""}
                    </p>
                  </div>
                  <span className="swiss-num font-mono text-sm font-semibold text-accent">
                    {formatearMoneda(h.precio_unitario)}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>
      ) : null}
    </div>
  );
}
