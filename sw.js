const CACHE = "kanban-v105";
const SHELL = ["/", "/index.html", "/manifest.webmanifest", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/icon-180.png"];
self.addEventListener("install", function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(SHELL); }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (ks) { return Promise.all(ks.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); })); }).then(function () { return self.clients.claim(); }));
});
self.addEventListener("fetch", function (e) {
  var url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== self.location.origin) return;
  if (url.pathname.indexOf("/api/") === 0) return;
  var isDoc = e.request.mode === "navigate" || e.request.destination === "document";
  if (!isDoc && (/\.json$/.test(url.pathname) || url.pathname.indexOf("/kanban/") === 0)) {
    e.respondWith(fetch(e.request).then(function (r) { var c = r.clone(); caches.open(CACHE).then(function (cc) { cc.put(e.request, c); }); return r; }).catch(function () { return caches.match(e.request); }));
    return;
  }
  if (isDoc) {
    e.respondWith(fetch(e.request).then(function (r) { var c = r.clone(); caches.open(CACHE).then(function (cc) { cc.put(e.request, c); }); return r; }).catch(function () { return caches.match(e.request, { ignoreSearch: true }).then(function (h) { return h || caches.match("/"); }); }));
    return;
  }
  e.respondWith(caches.match(e.request, { ignoreSearch: isDoc }).then(function (hit) {
    var net = fetch(e.request).then(function (r) { var c = r.clone(); caches.open(CACHE).then(function (cc) { cc.put(e.request, c); }); return r; }).catch(function () {
      if (hit) return hit;
      return undefined;
    });
    return hit || net;
  }));
});
