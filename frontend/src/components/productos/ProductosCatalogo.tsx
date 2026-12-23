"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Check, Plus, RefreshCw, Search } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import {
  formatearMoneda,
  formatearPorcentaje,
  listarCategorias,
  listarProductos,
  type Categoria,
  type Producto,
} from "@/lib/productos-api";

async function cargarCatalogo(signal?: AbortSignal): Promise<{
  productos: Producto[];
  categorias: Categoria[];
}> {
  const [productos, categorias] = await Promise.all([
    listarProductos(undefined, signal),
    listarCategorias(signal),
  ]);
  return { productos, categorias };
}

/**
 * Listado operativo del catálogo de productos conectado en vivo a FastAPI.
 * Responsive mobile-first: tarjetas apiladas en 375px y tabla suiza en escritorio.
 */
export function ProductosCatalogo() {
  const searchParams = useSearchParams();
  const skuRecienCreado = searchParams.get("creado");

  const [productos, setProductos] = useState<Producto[]>([]);
  const [categorias, setCategorias] = useState<Categoria[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<ErrorAmigable | null>(null);

  const [busqueda, setBusqueda] = useState("");
  const [categoriaFiltro, setCategoriaFiltro] = useState("");

  const recargar = useCallback(async () => {
    setCargando(true);
    setError(null);
    try {
      const datos = await cargarCatalogo();
      setProductos(datos.productos);
      setCategorias(datos.categorias);
    } catch (err) {
      setError(normalizarErrorCliente(err));
    } finally {
      setCargando(false);
    }
  }, []);

  useEffect(() => {
    let activo = true;
    const controller = new AbortController();

    cargarCatalogo(controller.signal)
      .then((datos) => {
        if (!activo || controller.signal.aborted) return;
        setProductos(datos.productos);
        setCategorias(datos.categorias);
        setError(null);
      })
      .catch((err) => {
        if (!activo || controller.signal.aborted) return;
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
  }, []);

  const categoriasPorId = new Map(categorias.map((c) => [c.id, c.nombre]));
  const termino = busqueda.trim().toLowerCase();

  const productosFiltrados = productos.filter((prod) => {
    if (categoriaFiltro && String(prod.categoria_id) !== categoriaFiltro) {
      return false;
    }
    if (!termino) return true;
    return (
      prod.nombre.toLowerCase().includes(termino) ||
      prod.sku.toLowerCase().includes(termino)
    );
  });

  return (
    <div className="space-y-6">
      {skuRecienCreado ? (
        <div
          role="status"
          className="flex items-center gap-2.5 border border-border-strong bg-surface px-4 py-3 text-sm text-ink"
        >
          <Check className="h-4 w-4 shrink-0 text-accent" aria-hidden="true" />
          <span>
            Producto <strong className="font-mono text-accent">{skuRecienCreado}</strong> creado
            correctamente y disponible en el catálogo.
          </span>
        </div>
      ) : null}

      {error ? (
        <ErrorBanner error={error} onRetry={() => void recargar()} />
      ) : null}

      {/* Barra de filtros */}
      <div className="grid grid-cols-1 gap-3 border border-border bg-surface p-4 sm:grid-cols-12">
        <div className="relative sm:col-span-6">
          <Search
            className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-ink-muted"
            aria-hidden="true"
          />
          <input
            type="search"
            value={busqueda}
            onChange={(event) => setBusqueda(event.target.value)}
            placeholder="Buscar por nombre o SKU..."
            aria-label="Buscar producto por nombre o SKU"
            className="w-full border border-border-strong bg-canvas py-2 pr-3 pl-9 text-sm text-ink placeholder:text-ink-muted focus:border-accent"
          />
        </div>

        <div className="sm:col-span-4">
          <select
            value={categoriaFiltro}
            onChange={(event) => setCategoriaFiltro(event.target.value)}
            aria-label="Filtrar por categoría"
            className="w-full border border-border-strong bg-canvas px-3 py-2 text-sm text-ink focus:border-accent"
          >
            <option value="">Todas las categorías</option>
            {categorias.map((categoria) => (
              <option key={categoria.id} value={String(categoria.id)}>
                {categoria.nombre}
              </option>
            ))}
          </select>
        </div>

        <div className="sm:col-span-2">
          <button
            type="button"
            onClick={() => void recargar()}
            disabled={cargando}
            className="inline-flex w-full items-center justify-center gap-1.5 border border-border-strong bg-canvas px-3 py-2 text-xs font-semibold uppercase tracking-wider text-ink-secondary transition-colors hover:bg-surface-hover hover:text-ink disabled:opacity-60"
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${cargando ? "animate-spin" : ""}`}
              aria-hidden="true"
            />
            Actualizar
          </button>
        </div>
      </div>

      {/* Estados de carga / vacío / listado */}
      {cargando ? (
        <p className="border border-border bg-surface p-6 text-sm text-ink-secondary">
          Cargando catálogo de productos...
        </p>
      ) : productosFiltrados.length === 0 ? (
        <div className="space-y-4 border border-border bg-surface p-6 text-center">
          <p className="text-sm text-ink-secondary">
            No se encontraron productos activos para los filtros aplicados.
          </p>
          <Link
            href="/productos/nuevo"
            className="inline-flex items-center gap-2 bg-accent px-4 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink transition-colors hover:bg-accent-hover"
          >
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            Crear primer producto
          </Link>
        </div>
      ) : (
        <>
          {/* Vista móvil (< 768px): tarjetas apiladas sin scroll horizontal */}
          <ul className="space-y-3 md:hidden">
            {productosFiltrados.map((prod) => (
              <li
                key={prod.id}
                className="space-y-3 border border-border bg-surface p-4"
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
                      {prod.sku} · {categoriasPorId.get(prod.categoria_id) ?? `Cat #${prod.categoria_id}`}
                    </p>
                    <h2 className="mt-0.5 truncate text-base font-semibold text-ink">
                      {prod.nombre}
                    </h2>
                  </div>
                  <span className="shrink-0 border border-border-strong px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-ink-secondary">
                    {prod.controla_stock ? `Stock: ${Number(prod.stock_actual)}` : "Stock libre"}
                  </span>
                </div>

                <dl className="grid grid-cols-3 gap-2 border-t border-border pt-3 text-xs">
                  <div>
                    <dt className="text-ink-muted">Precio</dt>
                    <dd className="swiss-num mt-0.5 font-mono font-semibold text-ink">
                      {formatearMoneda(prod.precio_venta)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">Costo</dt>
                    <dd className="swiss-num mt-0.5 font-mono text-ink-secondary">
                      {formatearMoneda(prod.costo_vigente)}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-ink-muted">Margen</dt>
                    <dd className="swiss-num mt-0.5 font-mono font-semibold text-accent">
                      {formatearPorcentaje(prod.margen_pct)}
                    </dd>
                  </div>
                </dl>
              </li>
            ))}
          </ul>

          {/* Vista escritorio (>= 768px): tabla tipográfica suiza */}
          <div className="hidden overflow-x-auto border border-border bg-surface md:block">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-border bg-canvas font-mono text-[11px] uppercase tracking-wider text-ink-muted">
                  <th className="px-4 py-3 font-semibold">SKU</th>
                  <th className="px-4 py-3 font-semibold">Producto</th>
                  <th className="px-4 py-3 font-semibold">Categoría</th>
                  <th className="px-4 py-3 text-right font-semibold">Precio</th>
                  <th className="px-4 py-3 text-right font-semibold">Costo vigente</th>
                  <th className="px-4 py-3 text-right font-semibold">Margen</th>
                  <th className="px-4 py-3 text-right font-semibold">Stock</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {productosFiltrados.map((prod) => (
                  <tr
                    key={prod.id}
                    className="transition-colors hover:bg-surface-hover"
                  >
                    <td className="px-4 py-3 font-mono text-xs text-ink-muted">
                      {prod.sku}
                    </td>
                    <td className="px-4 py-3 font-medium text-ink">
                      {prod.nombre}
                    </td>
                    <td className="px-4 py-3 text-ink-secondary">
                      {categoriasPorId.get(prod.categoria_id) ?? `Cat #${prod.categoria_id}`}
                    </td>
                    <td className="swiss-num px-4 py-3 text-right font-mono font-semibold text-ink">
                      {formatearMoneda(prod.precio_venta)}
                    </td>
                    <td className="swiss-num px-4 py-3 text-right font-mono text-ink-secondary">
                      {formatearMoneda(prod.costo_vigente)}
                    </td>
                    <td className="swiss-num px-4 py-3 text-right font-mono font-semibold text-accent">
                      {formatearPorcentaje(prod.margen_pct)}
                    </td>
                    <td className="swiss-num px-4 py-3 text-right font-mono text-xs text-ink-secondary">
                      {prod.controla_stock ? Number(prod.stock_actual) : "Opcional"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
