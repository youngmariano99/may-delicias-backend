// Service Worker mínimo para habilitar instalación PWA sin cachear datos financieros ni sesiones
self.addEventListener("install", () => {
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", () => {
  // Pass-through directo a la red para garantizar datos siempre frescos y seguros
});
