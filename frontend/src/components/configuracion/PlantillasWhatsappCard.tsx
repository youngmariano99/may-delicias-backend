"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Pencil, Plus, Trash2 } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import { CATALOGO_ERRORES_MD } from "@/lib/errors";
import {
  actualizarPlantillaWhatsapp,
  crearPlantillaWhatsapp,
  eliminarPlantillaWhatsapp,
} from "@/lib/operaciones-api";
import {
  listarPlantillasWhatsapp,
  type PlantillaWhatsapp,
} from "@/lib/pedidos-api";

type EventoWA = "CONFIRMACION" | "LISTO" | "SENA" | "OTRO";

export function PlantillasWhatsappCard() {
  const [plantillas, setPlantillas] = useState<PlantillaWhatsapp[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<ErrorAmigable | null>(null);

  const [mostrarForm, setMostrarForm] = useState(false);
  const [editandoId, setEditandoId] = useState<number | null>(null);
  const [nombre, setNombre] = useState("");
  const [evento, setEvento] = useState<EventoWA>("CONFIRMACION");
  const [contenido, setContenido] = useState("");
  const [guardando, setGuardando] = useState(false);
  const [confirmandoBajaId, setConfirmandoBajaId] = useState<number | null>(null);

  useEffect(() => {
    let activo = true;
    const controller = new AbortController();

    listarPlantillasWhatsapp(controller.signal)
      .then((lista) => {
        if (activo && !controller.signal.aborted) setPlantillas(lista);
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

  function limpiarForm() {
    setEditandoId(null);
    setNombre("");
    setEvento("CONFIRMACION");
    setContenido("");
    setMostrarForm(false);
  }

  function editar(p: PlantillaWhatsapp) {
    setEditandoId(p.id);
    setNombre(p.nombre);
    setEvento((p.evento as EventoWA) || "OTRO");
    setContenido(p.contenido);
    setMostrarForm(true);
    setError(null);
  }

  async function manejarGuardar(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (!nombre.trim() || !contenido.trim()) {
      setError({ codigo: "MD-CORE-001", mensaje: CATALOGO_ERRORES_MD["MD-CORE-001"], requestId: null });
      return;
    }

    setGuardando(true);
    try {
      const payload = { nombre: nombre.trim(), evento, contenido: contenido.trim() };
      if (editandoId !== null) {
        const actualizada = await actualizarPlantillaWhatsapp(editandoId, payload);
        setPlantillas((prev) => prev.map((p) => (p.id === editandoId ? actualizada : p)));
      } else {
        const nueva = await crearPlantillaWhatsapp(payload);
        setPlantillas((prev) => [nueva, ...prev]);
      }
      limpiarForm();
    } catch (err) {
      setError(normalizarErrorCliente(err));
    } finally {
      setGuardando(false);
    }
  }

  async function manejarEliminar(id: number) {
    setError(null);
    try {
      await eliminarPlantillaWhatsapp(id);
      setPlantillas((prev) => prev.filter((p) => p.id !== id));
      setConfirmandoBajaId(null);
    } catch (err) {
      setError(normalizarErrorCliente(err));
    }
  }

  return (
    <section
      aria-labelledby="titulo-plantillas-wa"
      className="space-y-5 border border-border bg-surface p-5 sm:p-6"
    >
      <div className="flex flex-col gap-3 border-b border-border pb-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="swiss-kicker">Variables: {"{cliente}"}, {"{detalle}"}, {"{total}"}</p>
          <h2 id="titulo-plantillas-wa" className="mt-1 text-base font-semibold text-ink">
            Plantillas de WhatsApp
          </h2>
        </div>
        <button
          type="button"
          onClick={() => (mostrarForm ? limpiarForm() : setMostrarForm(true))}
          className="inline-flex items-center justify-center gap-1.5 border border-accent bg-canvas px-3.5 py-2 text-xs font-semibold uppercase tracking-wider text-accent hover:bg-accent hover:text-accent-ink"
        >
          <Plus className="h-3.5 w-3.5" aria-hidden="true" />
          {mostrarForm ? "Cerrar" : "Nueva Plantilla"}
        </button>
      </div>

      {error ? <ErrorBanner error={error} onDismiss={() => setError(null)} /> : null}

      {mostrarForm ? (
        <form
          onSubmit={(event) => void manejarGuardar(event)}
          noValidate
          className="space-y-3 border border-border-strong bg-canvas p-4"
        >
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <input
              type="text"
              value={nombre}
              onChange={(event) => setNombre(event.target.value)}
              placeholder="Nombre único de plantilla *"
              aria-label="Nombre de la plantilla"
              className="border border-border bg-surface px-3 py-2 text-sm text-ink sm:col-span-2"
            />
            <select
              value={evento}
              onChange={(event) => setEvento(event.target.value as EventoWA)}
              aria-label="Evento"
              className="border border-border bg-surface px-3 py-2 text-sm text-ink"
            >
              <option value="CONFIRMACION">CONFIRMACION</option>
              <option value="LISTO">LISTO</option>
              <option value="SENA">SENA</option>
              <option value="OTRO">OTRO</option>
            </select>
          </div>

          <textarea
            rows={3}
            value={contenido}
            onChange={(event) => setContenido(event.target.value)}
            placeholder="Hola {cliente}! Tu pedido ({detalle}) por {total} está confirmado."
            aria-label="Contenido de la plantilla"
            className="w-full border border-border bg-surface p-3 text-sm text-ink"
          />

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={limpiarForm}
              className="border border-border px-3 py-1.5 text-xs uppercase text-ink-secondary"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={guardando}
              className="bg-accent px-4 py-1.5 text-xs font-semibold uppercase tracking-wider text-accent-ink hover:bg-accent-hover disabled:opacity-60"
            >
              {guardando ? "Guardando..." : editandoId ? "Actualizar" : "Crear"}
            </button>
          </div>
        </form>
      ) : null}

      {cargando ? (
        <p className="text-sm text-ink-secondary">Cargando plantillas...</p>
      ) : plantillas.length === 0 ? (
        <p className="text-sm text-ink-muted">No hay plantillas activas cargadas.</p>
      ) : (
        <ul className="divide-y divide-border border border-border bg-canvas">
          {plantillas.map((p) => (
            <li key={p.id} className="space-y-2 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-mono text-[11px] uppercase tracking-wider text-accent">
                    {p.evento}
                  </span>
                  <h3 className="text-sm font-semibold text-ink">{p.nombre}</h3>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => editar(p)}
                    className="inline-flex items-center gap-1 border border-border px-2.5 py-1 text-[11px] font-semibold uppercase text-ink-secondary hover:text-ink"
                  >
                    <Pencil className="h-3 w-3" aria-hidden="true" />
                    Editar
                  </button>
                  {confirmandoBajaId === p.id ? (
                    <button
                      type="button"
                      onClick={() => void manejarEliminar(p.id)}
                      className="bg-accent px-2.5 py-1 text-[11px] font-semibold uppercase text-accent-ink"
                    >
                      Confirmar baja
                    </button>
                  ) : (
                    <button
                      type="button"
                      onClick={() => setConfirmandoBajaId(p.id)}
                      aria-label={`Desactivar plantilla ${p.nombre}`}
                      className="p-1 text-ink-muted hover:text-accent"
                    >
                      <Trash2 className="h-4 w-4" aria-hidden="true" />
                    </button>
                  )}
                </div>
              </div>
              <p className="whitespace-pre-wrap text-xs leading-relaxed text-ink-secondary">
                {p.contenido}
              </p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
