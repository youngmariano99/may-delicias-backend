import type { Metadata, Viewport } from "next";
import { Suspense, type ReactNode } from "react";
import { AppShell } from "@/components/AppShell";
import "./globals.css";

export const metadata: Metadata = {
  title: "May Delicias — Gestión Gastronómica",
  description:
    "Sistema de gestión gastronómica: pedidos, catálogo, recetas progresivas, insumos y tablero de rentabilidad.",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  themeColor: "#0d0f12",
};

interface RootLayoutProps {
  children: ReactNode;
}

export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang="es" className="dark">
      <body className="min-h-screen bg-canvas text-ink antialiased">
        <Suspense fallback={<div className="min-h-screen bg-canvas text-ink" />}>
          <AppShell>{children}</AppShell>
        </Suspense>
      </body>
    </html>
  );
}
