"use client";

import { useEffect } from "react";

/**
 * Registra el Service Worker mínimo para habilitar "Instalar app" (PWA) en móvil.
 */
export function PwaRegistrar() {
  useEffect(() => {
    if (typeof window === "undefined" || !("serviceWorker" in navigator)) return;
    navigator.serviceWorker.register("/sw.js").catch(() => {
      // Silencioso en entornos donde SW no está permitido
    });
  }, []);

  return null;
}
