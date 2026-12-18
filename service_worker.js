/* Guarda la pantalla y los iconos para que la app abra sin red en la mano. */
const CACHE = "blancanieves-v1";
const FIJOS = ["./", "iconos/icono-192.png", "iconos/icono-512.png"];

self.addEventListener("install", (evento) => {
  evento.waitUntil(caches.open(CACHE).then((c) => c.addAll(FIJOS)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (evento) => {
  evento.waitUntil(
    caches.keys()
      .then((claves) => Promise.all(claves.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (evento) => {
  const url = new URL(evento.request.url);
  if (evento.request.method !== "GET" || url.pathname.startsWith("/api/")) return;
  evento.respondWith(
    caches.match(evento.request).then((guardado) =>
      guardado || fetch(evento.request).then((respuesta) => {
        caches.open(CACHE).then((c) => c.put(evento.request, respuesta.clone()));
        return respuesta;
      }).catch(() => caches.match("./"))));
});
