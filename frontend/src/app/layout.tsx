import type { Metadata, Viewport } from "next";
import { Suspense, type ReactNode } from "react";
import { AuthGate } from "@/components/AuthGate";
import { PwaRegistrar } from "@/components/PwaRegistrar";
import "./globals.css";

export const metadata: Metadata = {
  title: "May Delicias — Gestión Gastronómica",
  description:
    "Sistema de gestión gastronómica: pedidos, catálogo, recetas progresivas, insumos y tablero de rentabilidad.",
  manifest: "/manifest.webmanifest",
  appleWebApp: {
    capable: true,
    title: "May Delicias",
    statusBarStyle: "black-translucent",
  },
  icons: {
    icon: [
      { url: "/icon-192.png", sizes: "192x192", type: "image/png" },
      { url: "/icon-512.png", sizes: "512x512", type: "image/png" },
    ],
    apple: [{ url: "/apple-touch-icon.png", sizes: "180x180", type: "image/png" }],
  },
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
        <PwaRegistrar />
        <Suspense fallback={<div className="min-h-screen bg-canvas text-ink" />}>
          <AuthGate>{children}</AuthGate>
        </Suspense>
      </body>
    </html>
  );
}
