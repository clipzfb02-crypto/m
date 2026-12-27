/* global self, caches, fetch, location, Request, URL */
// Opens the app without a connection. The build fills in the two values below from
// the files it wrote, so any change to the app gives a new version of this file.
const VERSION = "__VERSION__";
/** Every file the app needs to start: [address, sha256 or null for the page itself]. */
const FILES = "__FILES__";

const CACHE = `app-${VERSION}`;
/** The folder the app lives in: "/" or, on GitHub Pages, "/m/". */
const PAGE = new URL("./", location).pathname;
const knownFiles = new Set(FILES.map(([url]) => url));

const isPage = (response) => (response.headers.get("content-type") ?? "").includes("text/html");

/** Downloads one version of the app, or fails if the server is part-way through changing to another. */
async function fill() {
  const cache = await caches.open(CACHE);
  await cache.addAll(
    FILES.filter(([, integrity]) => integrity).map(([url, integrity]) => new Request(url, { integrity, cache: "no-cache" })),
  );
  const page = await fetch(PAGE, { cache: "no-cache" });
  const scripts = [...(await page.clone().text()).matchAll(/[^"]*\/assets\/[^"]+/g)].map(([url]) => url);
  if (!page.ok || page.redirected || scripts.length === 0 || !scripts.every((url) => knownFiles.has(url))) {
    throw new Error("The page belongs to another version");
  }
  await cache.put(PAGE, page);
}

async function openPage(event) {
  const saved = await caches.match(PAGE, { cacheName: CACHE, ignoreVary: true });
  if (saved) return saved;
  // The files were cleared, for example by "Delete everything". Fetch them again for next time.
  event.waitUntil(fill().catch(() => undefined));
  return fetch(event.request);
}

async function openFile(request) {
  // Looks in the previous version too, for tabs that are still running it.
  const saved =
    (await caches.match(request, { cacheName: CACHE, ignoreVary: true })) ?? (await caches.match(request, { ignoreVary: true }));
  if (saved) return saved;
  const response = await fetch(request);
  // The server answers unknown addresses with the page. Never keep that as a script.
  if (response.ok && !isPage(response)) {
    const copy = response.clone();
    await caches.open(CACHE).then((cache) => cache.put(request, copy)).catch(() => undefined);
  }
  return response;
}

self.addEventListener("install", (event) => event.waitUntil(fill()));

self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      const older = (await caches.keys()).filter((name) => name.startsWith("app-") && name !== CACHE);
      // Keep the version before this one for a while. See openFile.
      await Promise.all(older.slice(0, -1).map((name) => caches.delete(name)));
      await self.clients.claim();
    })(),
  );
});

self.addEventListener("message", (event) => {
  if (event.data === "activate") event.waitUntil(self.skipWaiting());
});

self.addEventListener("fetch", (event) => {
  const { request } = event;
  const { origin, pathname } = new URL(request.url);
  if (request.method !== "GET" || origin !== location.origin || /^\/api(\/|$)/.test(pathname)) return;
  if (pathname.startsWith(`${PAGE}assets/`) || (pathname !== PAGE && knownFiles.has(pathname))) {
    event.respondWith(openFile(request));
  } else if (request.mode === "navigate") {
    event.respondWith(openPage(event));
  }
});
