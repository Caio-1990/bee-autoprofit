/**
 * Service worker mínimo (Épico L2): permite instalação PWA e delega
 * todos os pedidos à rede — sem cache offline de assets versionados.
 */
self.addEventListener("install", () => {
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", (event) => {
  event.respondWith(fetch(event.request));
});
