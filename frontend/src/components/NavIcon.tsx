import {
  ClipboardList,
  Layers,
  LayoutGrid,
  Package,
  ShoppingBag,
  SlidersHorizontal,
  Truck,
  Users,
} from "lucide-react";
import type { NavIconName } from "@/lib/navigation";

interface NavIconProps {
  icono: NavIconName;
  className?: string;
}

export function NavIcon({ icono, className = "h-4 w-4 shrink-0" }: NavIconProps) {
  const props = { className, strokeWidth: 1.75, "aria-hidden": true as const };

  switch (icono) {
    case "tablero":
      return <LayoutGrid {...props} />;
    case "pedidos":
      return <ClipboardList {...props} />;
    case "productos":
      return <Package {...props} />;
    case "insumos":
      return <Layers {...props} />;
    case "proveedores":
      return <Truck {...props} />;
    case "compras":
      return <ShoppingBag {...props} />;
    case "clientes":
      return <Users {...props} />;
    case "configuracion":
      return <SlidersHorizontal {...props} />;
  }
}
