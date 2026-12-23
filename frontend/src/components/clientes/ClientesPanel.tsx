"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Pencil, Plus, Search, Trash2 } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import { CATALOGO_ERRORES_MD } from "@/lib/errors";
import {
  actualizarCliente,
  buscarClientes,
  crearCliente,
  eliminarCliente,
} from "@/lib/operaciones-api";
import type { Cliente } from "@/lib/pedidos-api";

export function ClientesPanel() {
  const [clientes, setClientes] = useState<Cliente[]>([]);
  const [busqueda, setBusqueda] = useState("");
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<ErrorAmigable | null>(null);

  const [mostrarForm, setMostrarForm] = useState(false);
  const [editandoId, setEditandoId] = useState<number | null>(null);
  const [nombre, setNombre] = useState("");
  const [whatsapp, setWhatsapp] = useState("");
  const [notas, setNotas] = useState("");
  const [guardando, setGuardando] = useState(false);
  const [confirmandoBajaId, setConfirmandoBajaId] = useState<number | null>(null);

  useEffect(() => {
    let activo = true;
    const controller = new AbortController();

    buscarClientes(busqueda, controller.signal)
      .then((lista) => {
        if (!activo || controller.signal.aborted) return;
        setClientes(lista);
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
  }, [busqueda]);

  function abrirEdicion(cliente: Cliente) {
    setEditandoId(cliente.id);
    setNombre(cliente.nombre);
    setWhatsapp(cliente.whatsapp ?? "");
    setNotas(cliente.notas ?? "");
    setMostrarForm(true);
    setError(null);
  }

  function limpiarForm() {
    setEditandoId(null);
    setNombre("");
    setWhatsapp("");
    setNotas("");
    setMostrarForm(false);
  }

  async function manejarGuardar(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (!nombre.trim()) {
      setError({ codigo: "MD-CORE-001", mensaje: CATALOGO_ERRORES_MD["MD-CORE-001"], requestId: null });
      return;
    }

    setGuardando(true);
    try {
      const payload = {
        nombre: nombre.trim(),
        whatsapp: whatsapp.trim() || null,
        notas: notas.trim() || null,
      };
      if (editandoId !== null) {
        const actualizado = await actualizarCliente(editandoId, payload);
        setClientes((prev) => prev.map((c) => (c.id === editandoId ? actualizado : c)));
      } else {
        const nuevo = await crearCliente(payload);
        setClientes((prev) => [nuevo, ...prev]);
      }
      limpiarForm();
    } catch (err) {
      setError(normalizarErrorCliente(err));
    } finally {
      setGuardando(false);
    }
  }

  async function manejarBaja(id: number) {
    setError(null);
    try {
      await eliminarCliente(id);
      setClientes((prev) => prev.filter((c) => c.id !== id));
      setConfirmandoBajaId(null);
    } catch (err) {
      setError(normalizarErrorCliente(err));
    }
  }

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
            onChange={(event) => {
              setCargando(true);
              setBusqueda(event.target.value);
            }}
            placeholder="Buscar cliente por nombre o WhatsApp..."
            aria-label="Buscar cliente por nombre o WhatsApp"
            className="w-full border border-border-strong bg-canvas py-2 pr-3 pl-9 text-sm text-ink placeholder:text-ink-muted focus:border-accent"
          />
        </div>

        <button
          type="button"
          onClick={() => (mostrarForm ? limpiarForm() : setMostrarForm(true))}
          className="inline-flex items-center justify-center gap-2 bg-accent px-4 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink hover:bg-accent-hover"
        >
          <Plus className="h-3.5 w-3.5" aria-hidden="true" />
          {mostrarForm ? "Cerrar" : "Nuevo Cliente"}
        </button>
      </div>

      {mostrarForm ? (
        <form
          onSubmit={(event) => void manejarGuardar(event)}
          noValidate
          className="grid grid-cols-1 gap-3 border border-border-strong bg-surface p-4 sm:grid-cols-3"
        >
          <input
            type="text"
            value={nombre}
            onChange={(event) => setNombre(event.target.value)}
            placeholder="Nombre y apellido *"
            aria-label="Nombre del cliente"
            className="border border-border bg-canvas px-3 py-2 text-sm text-ink"
          />
          <input
            type="text"
            value={whatsapp}
            onChange={(event) => setWhatsapp(event.target.value)}
            placeholder="WhatsApp (ej. 54911...)"
            aria-label="WhatsApp"
            className="border border-border bg-canvas px-3 py-2 font-mono text-sm text-ink"
          />
          <input
            type="text"
            value={notas}
            onChange={(event) => setNotas(event.target.value)}
            placeholder="Dirección / notas de entrega"
            aria-label="Notas"
            className="border border-border bg-canvas px-3 py-2 text-sm text-ink"
          />
          <div className="sm:col-span-3 flex justify-end gap-2">
            <button
              type="button"
              onClick={limpiarForm}
              className="border border-border-strong bg-canvas px-4 py-2 text-xs font-semibold uppercase tracking-wider text-ink-secondary"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={guardando}
              className="bg-accent px-5 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink hover:bg-accent-hover disabled:opacity-60"
            >
              {guardando ? "Guardando..." : editandoId ? "Actualizar Cliente" : "Guardar Cliente"}
            </button>
          </div>
        </form>
      ) : null}

      {cargando ? (
        <p className="border border-border bg-surface p-6 text-sm text-ink-secondary">
          Cargando directorio de clientes...
        </p>
      ) : clientes.length === 0 ? (
        <p className="border border-border bg-surface p-6 text-sm text-ink-muted">
          No se encontraron clientes activos.
        </p>
      ) : (
        <ul className="divide-y divide-border border border-border bg-surface">
          {clientes.map((cli) => (
            <li
              key={cli.id}
              className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-ink">{cli.nombre}</p>
                <p className="font-mono text-xs text-ink-secondary">
                  {cli.whatsapp ?? "Sin WhatsApp"}
                </p>
                {cli.notas ? <p className="mt-0.5 text-xs text-ink-muted">{cli.notas}</p> : null}
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => abrirEdicion(cli)}
                  className="inline-flex items-center gap-1 border border-border-strong bg-canvas px-2.5 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-ink-secondary hover:border-accent hover:text-accent"
                >
                  <Pencil className="h-3 w-3" aria-hidden="true" />
                  Editar
                </button>

                {confirmandoBajaId === cli.id ? (
                  <>
                    <button
                      type="button"
                      onClick={() => void manejarBaja(cli.id)}
                      className="bg-accent px-2.5 py-1.5 text-[11px] font-semibold uppercase text-accent-ink"
                    >
                      Confirmar
                    </button>
                    <button
                      type="button"
                      onClick={() => setConfirmandoBajaId(null)}
                      className="border border-border px-2 py-1.5 text-[11px] text-ink-secondary"
                    >
                      No
                    </button>
                  </>
                ) : (
                  <button
                    type="button"
                    onClick={() => setConfirmandoBajaId(cli.id)}
                    aria-label={`Desactivar ${cli.nombre}`}
                    className="p-1.5 text-ink-muted hover:text-accent"
                  >
                    <Trash2 className="h-4 w-4" aria-hidden="true" />
                  </button>
                )}
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
