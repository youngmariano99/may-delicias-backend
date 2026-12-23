"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Plus } from "lucide-react";
import { ErrorBanner } from "@/components/ErrorBanner";
import { normalizarErrorCliente, type ErrorAmigable } from "@/lib/api";
import { CATALOGO_ERRORES_MD } from "@/lib/errors";
import {
  listarCompras,
  listarProveedores,
  registrarCompra,
  type Compra,
  type Proveedor,
} from "@/lib/operaciones-api";
import { ETIQUETAS_MEDIO_PAGO, type MedioPago } from "@/lib/pedidos-api";
import {
  esNumeroDecimalValido,
  formatearMoneda,
  listarInsumos,
  normalizarDecimalEntrada,
  type Insumo,
} from "@/lib/productos-api";

export function ComprasPanel() {
  const [compras, setCompras] = useState<Compra[]>([]);
  const [proveedores, setProveedores] = useState<Proveedor[]>([]);
  const [insumos, setInsumos] = useState<Insumo[]>([]);
  const [cargando, setCargando] = useState(true);
  const [error, setError] = useState<ErrorAmigable | null>(null);
  const [filtroProveedor, setFiltroProveedor] = useState("");

  const [mostrarAlta, setMostrarAlta] = useState(false);
  const [fecha, setFecha] = useState(() => new Date().toISOString().slice(0, 10));
  const [proveedorId, setProveedorId] = useState("");
  const [descripcion, setDescripcion] = useState("");
  const [montoTotal, setMontoTotal] = useState("");
  const [medioPago, setMedioPago] = useState<MedioPago>("EFECTIVO");
  const [insumoId, setInsumoId] = useState("");
  const [precioInsumo, setPrecioInsumo] = useState("");
  const [guardando, setGuardando] = useState(false);

  useEffect(() => {
    let activo = true;
    const controller = new AbortController();

    Promise.all([
      listarCompras(filtroProveedor ? Number(filtroProveedor) : undefined, controller.signal),
      listarProveedores(controller.signal),
      listarInsumos(controller.signal),
    ])
      .then(([listaCompras, listaProvs, listaInsumos]) => {
        if (!activo || controller.signal.aborted) return;
        setCompras(listaCompras);
        setProveedores(listaProvs);
        setInsumos(listaInsumos);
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
  }, [filtroProveedor]);

  async function manejarRegistrar(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    if (!descripcion.trim() || !esNumeroDecimalValido(montoTotal)) {
      setError({ codigo: "MD-CORE-001", mensaje: CATALOGO_ERRORES_MD["MD-CORE-001"], requestId: null });
      return;
    }
    const montoNorm = normalizarDecimalEntrada(montoTotal);
    if (Number(montoNorm) <= 0) {
      setError({ codigo: "MD-CLIC-002", mensaje: CATALOGO_ERRORES_MD["MD-CLIC-002"], requestId: null });
      return;
    }

    const actualizaciones = [];
    if (insumoId && precioInsumo.trim()) {
      if (!esNumeroDecimalValido(precioInsumo)) {
        setError({ codigo: "MD-INSU-003", mensaje: CATALOGO_ERRORES_MD["MD-INSU-003"], requestId: null });
        return;
      }
      actualizaciones.push({
        insumo_id: Number(insumoId),
        precio_unitario: normalizarDecimalEntrada(precioInsumo),
      });
    }

    setGuardando(true);
    try {
      const nueva = await registrarCompra({
        fecha: fecha || null,
        proveedor_id: proveedorId ? Number(proveedorId) : null,
        descripcion: descripcion.trim(),
        monto_total: montoNorm,
        medio_pago: medioPago,
        actualizaciones_precios: actualizaciones,
      });
      setCompras((prev) => [nueva, ...prev]);
      setDescripcion("");
      setMontoTotal("");
      setInsumoId("");
      setPrecioInsumo("");
      setMostrarAlta(false);
    } catch (err) {
      setError(normalizarErrorCliente(err));
    } finally {
      setGuardando(false);
    }
  }

  const totalListado = compras.reduce((acc, c) => acc + Number(c.monto_total), 0);

  return (
    <div className="space-y-6">
      {error ? <ErrorBanner error={error} onDismiss={() => setError(null)} /> : null}

      <div className="flex flex-col gap-3 border border-border bg-surface p-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-1 flex-wrap items-center gap-3">
          <select
            value={filtroProveedor}
            onChange={(event) => {
              setCargando(true);
              setFiltroProveedor(event.target.value);
            }}
            aria-label="Filtrar compras por proveedor"
            className="w-full border border-border-strong bg-canvas px-3 py-2 text-sm text-ink sm:w-64"
          >
            <option value="">Todos los proveedores</option>
            {proveedores.map((p) => (
              <option key={p.id} value={String(p.id)}>
                {p.nombre}
              </option>
            ))}
          </select>
          <span className="swiss-num font-mono text-xs text-ink-secondary">
            Total egresos: <strong className="text-ink">{formatearMoneda(totalListado)}</strong>
          </span>
        </div>

        <button
          type="button"
          onClick={() => setMostrarAlta((prev) => !prev)}
          className="inline-flex items-center justify-center gap-2 bg-accent px-4 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink hover:bg-accent-hover"
        >
          <Plus className="h-3.5 w-3.5" aria-hidden="true" />
          {mostrarAlta ? "Cerrar formulario" : "Registrar Compra"}
        </button>
      </div>

      {mostrarAlta ? (
        <form
          onSubmit={(event) => void manejarRegistrar(event)}
          noValidate
          className="space-y-4 border border-border-strong bg-surface p-5"
        >
          <p className="swiss-kicker">Egreso Append-Only · POST /compras</p>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <input
              type="date"
              value={fecha}
              onChange={(event) => setFecha(event.target.value)}
              aria-label="Fecha de la compra"
              className="border border-border bg-canvas px-3 py-2 font-mono text-sm text-ink"
            />
            <select
              value={proveedorId}
              onChange={(event) => setProveedorId(event.target.value)}
              aria-label="Proveedor"
              className="border border-border bg-canvas px-3 py-2 text-sm text-ink"
            >
              <option value="">Proveedor (opcional)</option>
              {proveedores.map((p) => (
                <option key={p.id} value={String(p.id)}>
                  {p.nombre}
                </option>
              ))}
            </select>
            <select
              value={medioPago}
              onChange={(event) => setMedioPago(event.target.value as MedioPago)}
              aria-label="Medio de pago"
              className="border border-border bg-canvas px-3 py-2 text-sm text-ink"
            >
              {(["EFECTIVO", "MERCADO_PAGO", "CUENTA_DNI", "TRANSFERENCIA"] as const).map((mp) => (
                <option key={mp} value={mp}>
                  {ETIQUETAS_MEDIO_PAGO[mp]}
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <input
              type="text"
              value={descripcion}
              onChange={(event) => setDescripcion(event.target.value)}
              placeholder="Detalle de insumos comprados *"
              aria-label="Descripción de la compra"
              className="border border-border bg-canvas px-3 py-2 text-sm text-ink sm:col-span-2"
            />
            <input
              type="text"
              inputMode="decimal"
              value={montoTotal}
              onChange={(event) => setMontoTotal(event.target.value)}
              placeholder="Monto total ARS *"
              aria-label="Monto total"
              className="swiss-num border border-border bg-canvas px-3 py-2 font-mono text-sm text-ink"
            />
          </div>

          <div className="grid grid-cols-1 gap-3 border-t border-border pt-3 sm:grid-cols-3">
            <select
              value={insumoId}
              onChange={(event) => setInsumoId(event.target.value)}
              aria-label="Actualizar precio de insumo (opcional)"
              className="border border-border bg-canvas px-3 py-2 text-sm text-ink sm:col-span-2"
            >
              <option value="">Vincular y actualizar precio de insumo (opcional)</option>
              {insumos.map((ins) => (
                <option key={ins.id} value={String(ins.id)}>
                  {ins.nombre} ({ins.unidad_medida})
                </option>
              ))}
            </select>
            <input
              type="text"
              inputMode="decimal"
              value={precioInsumo}
              onChange={(event) => setPrecioInsumo(event.target.value)}
              disabled={!insumoId}
              placeholder="Nuevo precio unit."
              aria-label="Nuevo precio unitario del insumo"
              className="swiss-num border border-border bg-canvas px-3 py-2 font-mono text-sm text-ink disabled:opacity-40"
            />
          </div>

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={guardando}
              className="bg-accent px-5 py-2 text-xs font-semibold uppercase tracking-wider text-accent-ink hover:bg-accent-hover disabled:opacity-60"
            >
              {guardando ? "Registrando..." : "Guardar Compra"}
            </button>
          </div>
        </form>
      ) : null}

      {cargando ? (
        <p className="border border-border bg-surface p-6 text-sm text-ink-secondary">
          Cargando registro de compras...
        </p>
      ) : compras.length === 0 ? (
        <p className="border border-border bg-surface p-6 text-sm text-ink-muted">
          No hay compras registradas.
        </p>
      ) : (
        <ul className="divide-y divide-border border border-border bg-surface">
          {compras.map((c) => (
            <li
              key={c.id}
              className="flex flex-col gap-2 p-4 sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="min-w-0">
                <p className="font-mono text-[11px] uppercase tracking-wider text-ink-muted">
                  {c.fecha} · {c.proveedor_nombre ?? "Proveedor general"} · {c.medio_pago}
                </p>
                <p className="mt-0.5 text-sm font-medium text-ink">{c.descripcion}</p>
              </div>
              <span className="swiss-num shrink-0 font-mono text-base font-semibold text-ink">
                {formatearMoneda(c.monto_total)}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
