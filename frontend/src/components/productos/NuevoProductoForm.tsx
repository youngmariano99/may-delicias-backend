"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { Save } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { CategoriaInlineSelector } from "@/components/productos/CategoriaInlineSelector";
import { ControlStockSwitch } from "@/components/productos/ControlStockSwitch";
import { RecetaProgresivaSection } from "@/components/productos/RecetaProgresivaSection";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import {
  validarFormularioProducto,
  type ModoReceta,
  type RecetaItemDraft,
} from "@/lib/producto-form-utils";
import {
  agregarInsumoReceta,
  crearProducto,
  listarCategorias,
  listarInsumos,
  normalizarDecimalEntrada,
  type Categoria,
  type Insumo,
} from "@/lib/productos-api";

/**
 * Formulario unificado en 1 pantalla para alta de productos sin retroceso:
 * datos base + categoría inline + switch controla_stock (OFF por defecto) + receta progresiva.
 */
export function NuevoProductoForm() {
  const router = useRouter();

  const [categorias, setCategorias] = useState<Categoria[]>([]);
  const [insumos, setInsumos] = useState<Insumo[]>([]);
  const [cargandoCatalogos, setCargandoCatalogos] = useState(true);
  const [errorCarga, setErrorCarga] = useState<ErrorAmigable | null>(null);

  const [sku, setSku] = useState("");
  const [nombre, setNombre] = useState("");
  const [categoriaId, setCategoriaId] = useState("");
  const [precioVenta, setPrecioVenta] = useState("");
  const [costoManual, setCostoManual] = useState("");
  const [controlaStock, setControlaStock] = useState(false);
  const [stockActual, setStockActual] = useState("0");

  const [modoReceta, setModoReceta] = useState<ModoReceta>("ninguna");
  const [rindeUnidades, setRindeUnidades] = useState("");
  const [itemsReceta, setItemsReceta] = useState<RecetaItemDraft[]>([]);

  const [guardando, setGuardando] = useState(false);
  const [errorFormulario, setErrorFormulario] = useState<ErrorAmigable | null>(null);
  const [productoParcialId, setProductoParcialId] = useState<number | null>(null);

  useEffect(() => {
    let activo = true;
    const controller = new AbortController();

    Promise.all([listarCategorias(controller.signal), listarInsumos(controller.signal)])
      .then(([listaCategorias, listaInsumos]) => {
        if (!activo || controller.signal.aborted) return;
        setCategorias(listaCategorias);
        setInsumos(listaInsumos);
        setErrorCarga(null);
      })
      .catch((error) => {
        if (!activo || controller.signal.aborted) return;
        setErrorCarga(normalizarErrorCliente(error));
      })
      .finally(() => {
        if (activo && !controller.signal.aborted) {
          setCargandoCatalogos(false);
        }
      });

    return () => {
      activo = false;
      controller.abort();
    };
  }, []);

  async function manejarSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorFormulario(null);

    const errorValidacion = validarFormularioProducto({
      sku,
      nombre,
      categoriaId,
      precioVenta,
      costoManual,
      controlaStock,
      stockActual,
      modoReceta,
      rindeUnidades,
      itemsReceta,
    });
    if (errorValidacion) {
      setErrorFormulario(errorValidacion);
      return;
    }

    setGuardando(true);
    try {
      let productoId = productoParcialId;
      let skuCreado = sku.trim();

      if (productoId === null) {
        const creado = await crearProducto({
          sku: skuCreado,
          nombre: nombre.trim(),
          categoria_id: Number(categoriaId),
          precio_venta: normalizarDecimalEntrada(precioVenta),
          costo_unitario_manual:
            costoManual.trim() !== "" ? normalizarDecimalEntrada(costoManual) : null,
          rinde_unidades:
            modoReceta === "nivel2" && rindeUnidades.trim() !== ""
              ? normalizarDecimalEntrada(rindeUnidades)
              : null,
          controla_stock: controlaStock,
          stock_actual:
            controlaStock && stockActual.trim() !== ""
              ? normalizarDecimalEntrada(stockActual)
              : "0",
        });
        productoId = creado.id;
        skuCreado = creado.sku;
        setProductoParcialId(creado.id);
      }

      if (modoReceta !== "ninguna" && itemsReceta.length > 0) {
        for (const item of itemsReceta) {
          await agregarInsumoReceta(productoId, {
            insumo_id: item.insumoId,
            cantidad_tanda:
              modoReceta === "nivel2" ? normalizarDecimalEntrada(item.cantidadTanda) : null,
            merma_pct:
              modoReceta === "nivel2" && item.mermaPct.trim() !== ""
                ? normalizarDecimalEntrada(item.mermaPct)
                : "0",
          });
        }
      }

      router.push(`/productos?creado=${encodeURIComponent(skuCreado)}`);
    } catch (error) {
      setErrorFormulario(normalizarErrorCliente(error));
    } finally {
      setGuardando(false);
    }
  }

  const bloqueoBase = guardando || productoParcialId !== null;

  return (
    <form onSubmit={(event) => void manejarSubmit(event)} noValidate className="space-y-6">
      {errorCarga ? (
        <ErrorBanner error={errorCarga} onDismiss={() => setErrorCarga(null)} />
      ) : null}

      {errorFormulario ? (
        <ErrorBanner error={errorFormulario} onDismiss={() => setErrorFormulario(null)} />
      ) : null}

      <section
        aria-labelledby="titulo-datos-base"
        className="space-y-5 border border-border bg-surface p-5 sm:p-6"
      >
        <div className="space-y-1 border-b border-border pb-4">
          <p className="swiss-kicker">Paso 1 · Datos esenciales</p>
          <h2 id="titulo-datos-base" className="text-base font-semibold text-ink">
            Información Comercial y Stock
          </h2>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <label
              htmlFor="producto-sku"
              className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
            >
              SKU <span className="text-accent">*</span>
            </label>
            <input
              id="producto-sku"
              name="sku"
              type="text"
              required
              maxLength={50}
              value={sku}
              onChange={(event) => setSku(event.target.value)}
              disabled={bloqueoBase}
              placeholder="Ej: EMP-CARNE-12"
              className="w-full border border-border-strong bg-canvas px-3 py-2.5 font-mono text-sm text-ink placeholder:text-ink-muted focus:border-accent disabled:opacity-60"
            />
          </div>

          <div className="space-y-1.5">
            <label
              htmlFor="producto-nombre"
              className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
            >
              Nombre del producto <span className="text-accent">*</span>
            </label>
            <input
              id="producto-nombre"
              name="nombre"
              type="text"
              required
              maxLength={150}
              value={nombre}
              onChange={(event) => setNombre(event.target.value)}
              disabled={bloqueoBase}
              placeholder="Ej: Docena de Empanadas de Carne"
              className="w-full border border-border-strong bg-canvas px-3 py-2.5 text-sm text-ink placeholder:text-ink-muted focus:border-accent disabled:opacity-60"
            />
          </div>
        </div>

        <CategoriaInlineSelector
          categorias={categorias}
          cargandoCategorias={cargandoCatalogos}
          valorSeleccionado={categoriaId}
          onSeleccionar={setCategoriaId}
          onCategoriaCreada={(nueva) =>
            setCategorias((prev) =>
              [...prev, nueva].sort((a, b) => a.nombre.localeCompare(b.nombre, "es"))
            )
          }
          deshabilitado={bloqueoBase}
        />

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <label
              htmlFor="producto-precio"
              className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
            >
              Precio de venta (ARS) <span className="text-accent">*</span>
            </label>
            <input
              id="producto-precio"
              name="precio_venta"
              type="text"
              inputMode="decimal"
              required
              value={precioVenta}
              onChange={(event) => setPrecioVenta(event.target.value)}
              disabled={bloqueoBase}
              placeholder="Ej: 18000.00"
              className="swiss-num w-full border border-border-strong bg-canvas px-3 py-2.5 font-mono text-sm text-ink placeholder:text-ink-muted focus:border-accent disabled:opacity-60"
            />
          </div>

          <div className="space-y-1.5">
            <label
              htmlFor="producto-costo-manual"
              className="block text-xs font-semibold uppercase tracking-wider text-ink-secondary"
            >
              Costo unitario manual (opcional)
            </label>
            <input
              id="producto-costo-manual"
              name="costo_unitario_manual"
              type="text"
              inputMode="decimal"
              value={costoManual}
              onChange={(event) => setCostoManual(event.target.value)}
              disabled={bloqueoBase}
              placeholder="Ej: 7500.00"
              className="swiss-num w-full border border-border-strong bg-canvas px-3 py-2.5 font-mono text-sm text-ink placeholder:text-ink-muted focus:border-accent disabled:opacity-60"
            />
          </div>
        </div>

        <ControlStockSwitch
          controlaStock={controlaStock}
          stockActual={stockActual}
          onToggle={() => setControlaStock((prev) => !prev)}
          onCambiarStock={setStockActual}
          deshabilitado={bloqueoBase}
        />
      </section>

      <RecetaProgresivaSection
        modo={modoReceta}
        onCambiarModo={setModoReceta}
        insumosDisponibles={insumos}
        cargandoInsumos={cargandoCatalogos}
        items={itemsReceta}
        onCambiarItems={setItemsReceta}
        rindeUnidades={rindeUnidades}
        onCambiarRinde={setRindeUnidades}
        precioVenta={precioVenta}
        deshabilitado={guardando}
      />

      <div className="flex flex-col-reverse gap-3 border-t border-border pt-5 sm:flex-row sm:items-center sm:justify-between">
        <Link
          href="/productos"
          className="inline-flex items-center justify-center border border-border-strong bg-surface px-4 py-2.5 text-xs font-semibold uppercase tracking-wider text-ink-secondary transition-colors hover:bg-surface-hover hover:text-ink"
        >
          Volver al catálogo
        </Link>

        <button
          type="submit"
          disabled={guardando}
          className="inline-flex items-center justify-center gap-2 bg-accent px-6 py-2.5 text-xs font-semibold uppercase tracking-wider text-accent-ink transition-colors hover:bg-accent-hover disabled:cursor-not-allowed disabled:opacity-60"
        >
          <Save className="h-4 w-4" aria-hidden="true" />
          {guardando
            ? "Guardando..."
            : productoParcialId !== null
              ? "Reintentar vincular receta"
              : "Guardar producto"}
        </button>
      </div>
    </form>
  );
}
