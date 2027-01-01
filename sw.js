// Enseña los avisos de Torneplay en el navegador y en el iPhone con Torneplay en la pantalla de inicio.
// Solo eso: no guarda páginas ni se mete en nada más de la web.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

self.addEventListener("push", (event) => {
  let data = {};
  try {
    data = event.data ? event.data.json() : {};
  } catch {
    data = {};
  }
  const scope = self.registration.scope;
  event.waitUntil(
    self.registration.showNotification(String(data.title || "Torneplay"), {
      body: String(data.body || ""),
      icon: new URL("/torneplay-icono.png", scope).href,
      tag: data.tag ? String(data.tag) : undefined,
      renotify: Boolean(data.tag),
      data: { open: typeof data.open === "string" && data.open.startsWith("?") ? data.open : "" },
    }),
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const scope = self.registration.scope;
  // Solo páginas de aquí: «?t=…&c=…&e=…» dentro del alcance de este programa.
  const target = new URL(event.notification.data?.open || "", scope).href;
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then((windows) => {
      const open = windows.find((w) => w.url.startsWith(scope));
      if (open) return open.navigate(target).then((w) => (w || open).focus());
      return self.clients.openWindow(target);
    }),
  );
});
