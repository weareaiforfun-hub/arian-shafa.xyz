// Charts & Chapters offline helper. Keeps the site's own files so stories open without internet.
// Pages: fresh when online, the saved copy when not. Other files: the saved copy, else the network (and keep it).
// "Save all" (from the ? menu, or automatically when opened from the home screen) stores every story at once.
const V = "cc-dea2ce416631";
const CORE = ["./", "manifest.webmanifest", "assets/site.css", "assets/help.css", "assets/help.js", "assets/icon.svg", "assets/icon-192.png", "assets/apple-touch-icon.png"];
const ALL = ["./", "air/", "air/deaths.csv", "air/hourly2025.json", "air/longrun.csv", "air/nl.json", "air/nye.csv", "air/nyewind.csv", "air/page.html", "air/stations.csv", "air/wind2025.json", "air/world_pm25.csv", "assets/D3-LICENSE.txt", "assets/apple-touch-icon.png", "assets/d3.min.js", "assets/help.css", "assets/help.js", "assets/icon-192.png", "assets/icon-512.png", "assets/icon.svg", "assets/runtime.js", "assets/site.css", "compute/", "compute/bench.csv", "compute/elec.csv", "compute/hw.csv", "compute/meta.json", "compute/models.csv", "compute/page.html", "kilo/", "kilo/baron.json", "kilo/diet.csv", "kilo/herds.json", "kilo/landuse.csv", "kilo/mammals.csv", "kilo/page.html", "kilo/since1850.csv", "kilo/species.csv", "kilo/tracks.csv", "manifest.webmanifest", "names/", "names/collapses.csv", "names/focus.csv", "names/lookup.json", "names/page.html", "names/totals.csv", "passport/", "passport/cdec.csv", "passport/countries.csv", "passport/meta.json", "passport/mountain.csv", "passport/page.html", "passport/world.csv", "pension/", "pension/aow.csv", "pension/eu_edu.csv", "pension/eu_hly.csv", "pension/eu_pension.csv", "pension/nl.csv", "pension/nl_nat.csv", "pension/page.html", "risk/", "risk/causes.csv", "risk/curated.json", "risk/lt.csv", "risk/nltime.csv", "risk/page.html", "sky/", "sky/altitude.csv", "sky/debris.csv", "sky/page.html", "sky/planned.csv", "sky/sky_by_year.csv", "tea/", "tea/countries.csv", "tea/fao.csv", "tea/fresh.csv", "tea/langs.csv", "tea/page.html", "tea/routes.json", "tea/voyages.csv", "tea/wold.json", "tea/world.json", "winds/", "winds/land.json", "winds/logbook_sample.csv", "winds/page.html", "winds/then_now_sample.csv"];
const url = (p) => new URL(p, self.registration.scope).href;

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(V).then((c) => c.addAll(CORE.map(url))).catch(() => {}));
  self.skipWaiting();
});
self.addEventListener("activate", (e) => {
  e.waitUntil((async () => {
    const keys = (await caches.keys()).filter((k) => k.startsWith("cc-") && k !== V);
    let hadAll = false;
    for (const k of keys) { if (await (await caches.open(k)).match(url("__all__"))) hadAll = true; await caches.delete(k); }
    await self.clients.claim();
    if (hadAll) await saveAll();   // an update keeps the stories offline for people who saved them
  })());
});

async function saveAll() {
  const c = await caches.open(V);
  let got = 0;
  for (const p of ALL) {
    const u = url(p);
    if (await c.match(u)) { got++; continue; }
    try { const r = await fetch(u, { cache: "no-cache" }); if (r.ok) { await c.put(u, r); got++; } } catch (err) { /* offline */ }
  }
  if (got === ALL.length) await c.put(url("__all__"), new Response("1"));
  return { got, of: ALL.length };
}
async function status() {
  const c = await caches.open(V);
  let got = 0;
  for (const p of ALL) if (await c.match(url(p))) got++;
  return { got, of: ALL.length };
}

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return;
  const u = new URL(req.url);
  if (u.origin !== location.origin) return;
  const key = u.origin + u.pathname;
  if (req.mode === "navigate") {
    e.respondWith((async () => {
      try {
        const r = await fetch(req);
        if (r.ok) { const c = await caches.open(V); c.put(key, r.clone()); }
        return r;
      } catch (err) {
        const c = await caches.open(V);
        return (await c.match(key)) || (await c.match(key + (key.endsWith("/") ? "index.html" : "/"))) || (await c.match(url("./"))) || Response.error();
      }
    })());
    return;
  }
  e.respondWith((async () => {
    const c = await caches.open(V);
    const hit = await c.match(key);
    if (hit) return hit;
    const r = await fetch(req);
    if (r.ok) c.put(key, r.clone());
    return r;
  })());
});

self.addEventListener("message", (e) => {
  const port = e.ports[0];
  if (e.data?.type === "save-all") e.waitUntil(saveAll().then((d) => port?.postMessage(d)));
  if (e.data?.type === "status") e.waitUntil(status().then((d) => port?.postMessage(d)));
});
