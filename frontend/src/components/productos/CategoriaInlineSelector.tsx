"use client";

import { useState } from "react";
import { Check, Plus, X } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import { CATALOGO_ERRORES_MD } from "@/lib/errors";
import { crearCategoria, type Categoria } from "@/lib/productos-api";

interface CategoriaInlineSelectorProps {
  categorias: readonly Categoria[];
  cargandoCategorias: boolean;
  valorSeleccionado: string;
  onSeleccionar: (categoriaId: string) => void;
  onCategoriaCreada: (categoria: Categoria) => void;
  deshabilitado?: boolean;
}

/**
 * Selector de categoría con alta inline (POST /categorias) sin abandonar el formulario.
 */
export function CategoriaInlineSelector({
  categorias,
  cargandoCategorias,
  valorSeleccionado,
  onSeleccionar,
  onCategoriaCreada,
  deshabilitado = false,
}: CategoriaInlineSelectorProps) {
  const [mostrandoInline, setMostrandoInline] = useState(false);
  const [nombreNueva, setNombreNueva] = useState("");
  const [creando, setCreando] = useState(false);
  const [errorInline, setErrorInline] = useState<ErrorAmigable | null>(null);
  const [confirmacion, setConfirmacion] = useState<string | null>(null);

  async function manejarCrearInline() {
    const limpio = nombreNueva.trim();
    if (!limpio) {
      setErrorInline({
        codigo: "MD-CORE-001",
        mensaje: CATALOGO_ERRORES_MD["MD-CORE-001"],
        requestId: null,
      });
      return;
    }

    setCreando(true);
    setErrorInline(null);
    setConfirmacion(null);

    try {
      const nueva = await crearCategoria(limpio);
      onCategoriaCreada(nueva);
      onSeleccionar(String(nueva.id));
      setNombreNueva("");
      setMostrandoInline(false);
      setConfirmacion(`Categoría "${nueva.nombre}" creada y seleccionada.`);
    } catch (error) {
      setErrorInline(normalizarErrorCliente(error));
    } finally {
      setCreando(false);
    }
  }

  return (
    <div className="space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <label
          htmlFor="producto-categoria"
          className="text-xs font-semibold uppercase tracking-wider text-ink-secondary"
        >
          Categoría <span className="text-accent">*</span>
        </label>
        <button
          type="button"
          disabled={deshabilitado || creando}
          onClick={() => {
            setMostrandoInline((prev) => !prev);
            setErrorInline(null);
          }}
          className="inline-flex items-center gap-1 font-mono text-[11px] font-semibold uppercase tracking-wider text-accent transition-colors hover:text-accent-hover disabled:opacity-50"
        >
          {mostrandoInline ? (
            <>
              <X className="h-3.5 w-3.5" aria-hidden="true" />
              Cancelar
            </>
          ) : (
            <>
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              Nueva categoría
            </>
          )}
        </button>
      </div>

      <select
        id="producto-categoria"
        name="categoria_id"
        value={valorSeleccionado}
        onChange={(event) => {
          onSeleccionar(event.target.value);
          setConfirmacion(null);
        }}
        disabled={deshabilitado || cargandoCategorias}
        required
        className="w-full border border-border-strong bg-canvas px-3 py-2.5 text-sm text-ink transition-colors focus:border-accent disabled:opacity-60"
      >
        <option value="">
          {cargandoCategorias
            ? "Cargando categorías..."
            : categorias.length === 0
              ? "Sin categorías activas — creá una inline"
              : "Seleccioná una categoría"}
        </option>
        {categorias.map((categoria) => (
          <option key={categoria.id} value={String(categoria.id)}>
            {categoria.nombre}
          </option>
        ))}
      </select>

      {mostrandoInline ? (
        <div className="space-y-3 border border-border-strong bg-canvas p-3.5">
          <p className="swiss-kicker">Alta rápida inline · POST /categorias</p>
          <div className="flex flex-col gap-2 sm:flex-row">
            <input
              type="text"
              value={nombreNueva}
              onChange={(event) => setNombreNueva(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  event.preventDefault();
                  void manejarCrearInline();
                }
              }}
              maxLength={100}
              placeholder="Ej: Tartas Dulces, Sandwiches..."
              aria-label="Nombre de la nueva categoría"
              disabled={creando}
              className="min-w-0 flex-1 border border-border bg-surface px-3 py-2 text-sm text-ink placeholder:text-ink-muted focus:border-accent"
            />
            <button
              type="button"
              onClick={() => void manejarCrearInline()}
              disabled={creando}
              className="inline-flex shrink-0 items-center justify-center gap-1.5 bg-accent px-4 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink transition-colors hover:bg-accent-hover disabled:opacity-60"
            >
              <Check className="h-3.5 w-3.5" aria-hidden="true" />
              {creando ? "Creando..." : "Crear"}
            </button>
          </div>

          {errorInline ? (
            <ErrorBanner
              error={errorInline}
              onDismiss={() => setErrorInline(null)}
            />
          ) : null}
        </div>
      ) : null}

      {confirmacion ? (
        <p className="font-mono text-xs text-ink-secondary" role="status">
          {confirmacion}
        </p>
      ) : null}
    </div>
  );
}
