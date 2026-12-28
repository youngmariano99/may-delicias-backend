"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { LogOut, Menu, X } from "lucide-react";
import { NavIcon } from "@/components/NavIcon";
import { esRutaActiva, RUTAS_NAVEGACION } from "@/lib/navigation";

interface AppShellProps {
  children: ReactNode;
  usuarioEmail?: string | null;
  onCerrarSesion?: () => void;
}

const RUTAS_MOVIL_INFERIOR = RUTAS_NAVEGACION.filter(
  (ruta) => ruta.accesoMovilPrincipal
);

export function AppShell({ children, usuarioEmail, onCerrarSesion }: AppShellProps) {
  const pathname = usePathname();
  const [menuAbierto, setMenuAbierto] = useState(false);

  const rutaActual =
    RUTAS_NAVEGACION.find((item) => esRutaActiva(pathname, item.href)) ??
    RUTAS_NAVEGACION[0];

  useEffect(() => {
    if (!menuAbierto) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMenuAbierto(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [menuAbierto]);

  return (
    <div className="flex min-h-screen w-full bg-canvas text-ink">
      {/* Navegación lateral fija en escritorio (>= 1024px) */}
      <aside
        aria-label="Navegación principal"
        className="hidden lg:flex lg:w-64 lg:shrink-0 lg:flex-col lg:border-r lg:border-border lg:bg-surface"
      >
        <div className="border-b border-border px-6 py-6">
          <Link href="/" className="block space-y-1">
            <span className="block font-mono text-[11px] font-semibold uppercase tracking-[0.18em] text-accent">
              Sistema Operativo
            </span>
            <span className="block text-lg font-semibold tracking-tight text-ink">
              May Delicias
            </span>
          </Link>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4">
          <ul className="space-y-1">
            {RUTAS_NAVEGACION.map((item) => {
              const activa = esRutaActiva(pathname, item.href);
              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    aria-current={activa ? "page" : undefined}
                    className={`flex items-center gap-3 border-l-2 px-3 py-2.5 text-sm font-medium transition-colors ${
                      activa
                        ? "border-accent bg-surface-hover text-ink"
                        : "border-transparent text-ink-secondary hover:bg-surface-hover hover:text-ink"
                    }`}
                  >
                    <span className="w-5 font-mono text-[11px] text-ink-muted">
                      {item.codigo}
                    </span>
                    <NavIcon
                      icono={item.icono}
                      className={`h-4 w-4 shrink-0 ${
                        activa ? "text-accent" : "text-ink-muted"
                      }`}
                    />
                    <span className="truncate">{item.etiqueta}</span>
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>

        <div className="space-y-3 border-t border-border px-6 py-4">
          {usuarioEmail ? (
            <p className="truncate font-mono text-[11px] text-ink-secondary" title={usuarioEmail}>
              {usuarioEmail}
            </p>
          ) : null}
          {onCerrarSesion ? (
            <button
              type="button"
              onClick={onCerrarSesion}
              className="inline-flex w-full items-center justify-center gap-2 border border-border-strong bg-canvas px-3 py-2 text-xs font-semibold uppercase tracking-wider text-ink-secondary transition-colors hover:border-accent hover:text-accent"
            >
              <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
              Cerrar sesión
            </button>
          ) : (
            <p className="font-mono text-[11px] uppercase tracking-widest text-ink-muted">
              Diseño Suizo · Dark AA
            </p>
          )}
        </div>
      </aside>

      {/* Columna principal (Móvil + Escritorio) */}
      <div className="flex min-h-screen min-w-0 flex-1 flex-col">
        {/* Barra superior móvil (< 1024px) */}
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-border bg-surface/95 px-4 backdrop-blur-sm lg:hidden">
          <div className="flex min-w-0 items-center gap-3">
            <Link
              href="/"
              className="shrink-0 text-sm font-semibold tracking-tight text-ink"
            >
              May Delicias
            </Link>
            {rutaActual ? (
              <span className="truncate border-l border-border pl-3 font-mono text-[11px] uppercase tracking-wider text-ink-muted">
                {rutaActual.etiqueta}
              </span>
            ) : null}
          </div>

          <button
            type="button"
            onClick={() => setMenuAbierto((prev) => !prev)}
            aria-expanded={menuAbierto}
            aria-controls="nav-drawer-movil"
            aria-label={menuAbierto ? "Cerrar menú de navegación" : "Abrir menú de navegación"}
            className="inline-flex items-center gap-1.5 border border-border px-2.5 py-1.5 text-xs font-medium text-ink transition-colors hover:border-border-strong hover:bg-surface-hover"
          >
            {menuAbierto ? (
              <X className="h-4 w-4 text-accent" aria-hidden="true" />
            ) : (
              <Menu className="h-4 w-4" aria-hidden="true" />
            )}
            <span>Menú</span>
          </button>
        </header>

        {/* Cajón móvil con las 8 rutas completas del SITEMAP */}
        {menuAbierto ? (
          <div className="fixed inset-0 z-40 lg:hidden">
            <button
              type="button"
              aria-label="Cerrar navegación"
              onClick={() => setMenuAbierto(false)}
              className="absolute inset-0 bg-canvas/80"
            />
            <nav
              id="nav-drawer-movil"
              aria-label="Menú completo de navegación"
              className="relative flex h-full w-72 max-w-[85vw] flex-col border-r border-border bg-surface"
            >
              <div className="flex h-14 items-center justify-between border-b border-border px-4">
                <span className="font-mono text-xs font-semibold uppercase tracking-[0.16em] text-accent">
                  Navegación · 01–08
                </span>
                <button
                  type="button"
                  onClick={() => setMenuAbierto(false)}
                  aria-label="Cerrar menú"
                  className="p-1.5 text-ink-secondary hover:text-ink"
                >
                  <X className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>

              <ul className="flex-1 overflow-y-auto divide-y divide-border/60 px-2 py-2">
                {RUTAS_NAVEGACION.map((item) => {
                  const activa = esRutaActiva(pathname, item.href);
                  return (
                    <li key={item.href}>
                      <Link
                        href={item.href}
                        onClick={() => setMenuAbierto(false)}
                        aria-current={activa ? "page" : undefined}
                        className={`flex items-start gap-3 border-l-2 px-3 py-3 transition-colors ${
                          activa
                            ? "border-accent bg-surface-hover text-ink"
                            : "border-transparent text-ink-secondary hover:bg-surface-hover hover:text-ink"
                        }`}
                      >
                        <NavIcon
                          icono={item.icono}
                          className={`mt-0.5 h-4 w-4 shrink-0 ${
                            activa ? "text-accent" : "text-ink-muted"
                          }`}
                        />
                        <div className="min-w-0">
                          <span className="block text-sm font-medium leading-tight">
                            {item.etiqueta}
                          </span>
                          <span className="mt-0.5 block truncate text-xs text-ink-muted">
                            {item.descripcion}
                          </span>
                        </div>
                      </Link>
                    </li>
                  );
                })}
              </ul>

              {onCerrarSesion ? (
                <div className="space-y-2 border-t border-border p-4">
                  {usuarioEmail ? (
                    <p className="truncate font-mono text-[11px] text-ink-muted">
                      {usuarioEmail}
                    </p>
                  ) : null}
                  <button
                    type="button"
                    onClick={() => {
                      setMenuAbierto(false);
                      onCerrarSesion();
                    }}
                    className="inline-flex w-full items-center justify-center gap-2 border border-border-strong bg-canvas px-3 py-2 text-xs font-semibold uppercase tracking-wider text-ink-secondary hover:border-accent hover:text-accent"
                  >
                    <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
                    Cerrar sesión
                  </button>
                </div>
              ) : null}
            </nav>
          </div>
        ) : null}

        {/* Área de contenido principal */}
        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 pb-24 sm:px-6 lg:px-10 lg:py-8 lg:pb-10">
          {children}
        </main>

        {/* Barra inferior fija mobile-first (accesos rápidos + Menú) */}
        <nav
          aria-label="Accesos rápidos móviles"
          className="fixed inset-x-0 bottom-0 z-30 grid h-16 grid-cols-5 border-t border-border bg-surface lg:hidden"
        >
          {RUTAS_MOVIL_INFERIOR.map((item) => {
            const activa = esRutaActiva(pathname, item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={activa ? "page" : undefined}
                className={`flex min-w-0 flex-col items-center justify-center gap-1 px-1 text-[11px] font-medium transition-colors ${
                  activa ? "text-accent" : "text-ink-secondary hover:text-ink"
                }`}
              >
                <NavIcon icono={item.icono} className="h-4 w-4 shrink-0" />
                <span className="w-full truncate text-center">{item.etiqueta}</span>
              </Link>
            );
          })}
          <button
            type="button"
            onClick={() => setMenuAbierto(true)}
            aria-label="Ver todas las secciones"
            className={`flex min-w-0 flex-col items-center justify-center gap-1 px-1 text-[11px] font-medium transition-colors ${
              menuAbierto ? "text-accent" : "text-ink-secondary hover:text-ink"
            }`}
          >
            <Menu className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span className="w-full truncate text-center">Más</span>
          </button>
        </nav>
      </div>
    </div>
  );
}
