export type NavIconName =
  | "tablero"
  | "pedidos"
  | "productos"
  | "insumos"
  | "proveedores"
  | "compras"
  | "clientes"
  | "configuracion";

export interface NavItem {
  codigo: string;
  etiqueta: string;
  href: string;
  descripcion: string;
  icono: NavIconName;
  accesoMovilPrincipal: boolean;
}

/**
 * Mapa de navegación principal alineado 1:1 con docs/SITEMAP.md.
 */
export const RUTAS_NAVEGACION: readonly NavItem[] = [
  {
    codigo: "01",
    etiqueta: "Tablero",
    href: "/",
    descripcion: "Panel principal y rentabilidad",
    icono: "tablero",
    accesoMovilPrincipal: true,
  },
  {
    codigo: "02",
    etiqueta: "Pedidos",
    href: "/pedidos",
    descripcion: "Cuaderno digital y cobros",
    icono: "pedidos",
    accesoMovilPrincipal: true,
  },
  {
    codigo: "03",
    etiqueta: "Productos",
    href: "/productos",
    descripcion: "Catálogo y recetas progresivas",
    icono: "productos",
    accesoMovilPrincipal: true,
  },
  {
    codigo: "04",
    etiqueta: "Insumos",
    href: "/insumos",
    descripcion: "Materias primas y reposición",
    icono: "insumos",
    accesoMovilPrincipal: true,
  },
  {
    codigo: "05",
    etiqueta: "Proveedores",
    href: "/proveedores",
    descripcion: "Directorio e historial de precios",
    icono: "proveedores",
    accesoMovilPrincipal: false,
  },
  {
    codigo: "06",
    etiqueta: "Compras",
    href: "/compras",
    descripcion: "Registro de compras de insumos",
    icono: "compras",
    accesoMovilPrincipal: false,
  },
  {
    codigo: "07",
    etiqueta: "Clientes",
    href: "/clientes",
    descripcion: "Directorio y saldos",
    icono: "clientes",
    accesoMovilPrincipal: false,
  },
  {
    codigo: "08",
    etiqueta: "Configuración",
    href: "/configuracion",
    descripcion: "Marca, WhatsApp y estado del sistema",
    icono: "configuracion",
    accesoMovilPrincipal: false,
  },
] as const;

export function esRutaActiva(pathname: string, href: string): boolean {
  if (href === "/") {
    return pathname === "/";
  }
  return pathname === href || pathname.startsWith(`${href}/`);
}
