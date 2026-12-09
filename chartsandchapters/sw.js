// Charts & Chapters offline helper. Keeps the site's own files so stories open without internet.
// Pages: fresh when online, the saved copy when not. Other files: the saved copy, else the network (and keep it).
// "Save all" (from the ? menu, or automatically when opened from the home screen) stores every story at once.
const V = "cc-c5e8a5997f83";
const CORE = ["./", "manifest.webmanifest", "assets/site.css", "assets/help.css", "assets/help.js", "assets/icon.svg", "assets/icon-192.png", "assets/apple-touch-icon.png"];
const ALL = ["./", "air/", "air/deaths.csv", "air/hourly2025.json", "air/longrun.csv", "air/nl.json", "air/nye.csv", "air/nyewind.csv", "air/page.html", "air/stations.csv", "air/wind2025.json", "air/world_pm25.csv", "assets/D3-LICENSE.txt", "assets/apple-touch-icon.png", "assets/d3.min.js", "assets/help.css", "assets/help.js", "assets/icon-192.png", "assets/icon-512.png", "assets/icon.svg", "assets/runtime.js", "assets/site.css", "birthday/", "birthday/countries.csv", "birthday/eu_months.csv", "birthday/meta.json", "birthday/page.html", "birthday/us_13.csv", "birthday/us_days.csv", "compute/", "compute/bench.csv", "compute/elec.csv", "compute/hw.csv", "compute/meta.json", "compute/models.csv", "compute/page.html", "day/", "day/act.csv", "day/agg.csv", "day/alone.csv", "day/clock.csv", "day/meta.json", "day/page.html", "day/waves.csv", "day/week.csv", "fleet/", "fleet/flagmap.json", "fleet/flags.csv", "fleet/land.json", "fleet/map.json", "fleet/meta.json", "fleet/page.html", "fleet/pairs.csv", "fleet/trawl.json", "fleet/zones.csv", "hotter/", "hotter/annual.csv", "hotter/debilt.csv", "hotter/map.json", "hotter/meta.json", "hotter/monthly.csv", "hotter/page.html", "kilo/", "kilo/baron.json", "kilo/diet.csv", "kilo/herds.json", "kilo/landuse.csv", "kilo/mammals.csv", "kilo/page.html", "kilo/since1850.csv", "kilo/species.csv", "kilo/tracks.csv", "mama/", "mama/countries.csv", "mama/home.csv", "mama/housing.csv", "mama/leave.csv", "mama/meta.json", "mama/page.html", "mama/prices.csv", "mama/status.csv", "manifest.webmanifest", "names/", "names/collapses.csv", "names/focus.csv", "names/lookup.json", "names/page.html", "names/totals.csv", "passport/", "passport/cdec.csv", "passport/countries.csv", "passport/meta.json", "passport/mountain.csv", "passport/page.html", "passport/world.csv", "pension/", "pension/aow.csv", "pension/eu_edu.csv", "pension/eu_hly.csv", "pension/eu_pension.csv", "pension/nl.csv", "pension/nl_nat.csv", "pension/page.html", "risk/", "risk/causes.csv", "risk/curated.json", "risk/lt.csv", "risk/nltime.csv", "risk/page.html", "sea/", "sea/gauges.csv", "sea/global.csv", "sea/land.json", "sea/ms.csv", "sea/observed.csv", "sea/page.html", "sea/proj.csv", "sky/", "sky/altitude.csv", "sky/debris.csv", "sky/page.html", "sky/planned.csv", "sky/sky_by_year.csv", "streets/", "streets/born.csv", "streets/c/antwerpen.json", "streets/c/assen.json", "streets/c/athens.json", "streets/c/bangkok.json", "streets/c/basel.json", "streets/c/bayonne.json", "streets/c/belgrade.json", "streets/c/berlin.json", "streets/c/bern.json", "streets/c/bilbao.json", "streets/c/bolzano.json", "streets/c/braine-lalleud.json", "streets/c/brandenburg-an-der-havel.json", "streets/c/brugge.json", "streets/c/brussels.json", "streets/c/bucharest.json", "streets/c/budapest.json", "streets/c/capetown.json", "streets/c/chester-le-street.json", "streets/c/chorzow.json", "streets/c/copenhagen.json", "streets/c/crest.json", "streets/c/dresden.json", "streets/c/frankfurt-am-main.json", "streets/c/freiburg-im-breisgau.json", "streets/c/freising.json", "streets/c/fremantle.json", "streets/c/fuerth.json", "streets/c/gent.json", "streets/c/groningen.json", "streets/c/halle-saale.json", "streets/c/halle.json", "streets/c/hannover.json", "streets/c/kaiserslautern.json", "streets/c/lausanne.json", "streets/c/leiden.json", "streets/c/leipzig.json", "streets/c/leuven.json", "streets/c/liege.json", "streets/c/lisbon.json", "streets/c/luxembourg.json", "streets/c/madrid.json", "streets/c/mainz.json", "streets/c/minsk.json", "streets/c/mons.json", "streets/c/munich.json", "streets/c/namur.json", "streets/c/nantes.json", "streets/c/narva.json", "streets/c/nivelles.json", "streets/c/oldenburg.json", "streets/c/paris.json", "streets/c/pau.json", "streets/c/porto.json", "streets/c/rastede.json", "streets/c/rixensart.json", "streets/c/roeselare.json", "streets/c/saint-brieuc.json", "streets/c/sanfrancisco.json", "streets/c/sanpablo.json", "streets/c/stgallen.json", "streets/c/tallinn.json", "streets/c/tartu.json", "streets/c/tivat.json", "streets/c/vienna.json", "streets/c/warsaw.json", "streets/c/wiesbaden.json", "streets/c/wroclaw.json", "streets/c/zurich.json", "streets/cities.csv", "streets/page.html", "streets/roles.csv", "streets/top.csv", "tea/", "tea/countries.csv", "tea/fao.csv", "tea/fresh.csv", "tea/langs.csv", "tea/page.html", "tea/routes.json", "tea/voyages.csv", "tea/wold.json", "tea/world.json", "winds/", "winds/land.json", "winds/logbook_sample.csv", "winds/page.html", "winds/then_now_sample.csv", "words/", "words/meta.json", "words/page.html", "words/w-chi_sim.json", "words/w-eng.json", "words/w-fre.json", "words/w-ger.json", "words/w-heb.json", "words/w-ita.json", "words/w-rus.json", "words/w-spa.json"];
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
