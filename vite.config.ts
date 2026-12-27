import { createHash } from "node:crypto";
import { copyFileSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { cloudflare } from "@cloudflare/vite-plugin";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import type { Plugin } from "vite";
import { defineConfig } from "vitest/config";

/** Tells the service worker (public/sw.js) which files this build produced. */
function offlineFiles(base: string): Plugin {
  // Large and only needed for some features, so .wasm is saved the first time it is used.
  const skipped = /(^|\/)(sw\.js|404\.html|_headers|_redirects|wrangler\.json|\.[^/]+)$|\.(map|wasm)$/;
  return {
    name: "offline-files",
    apply: "build",
    // The Worker is built too, but only the browser needs these.
    applyToEnvironment: (environment) => environment.name === "client",
    writeBundle: {
      order: "post",
      handler({ dir }) {
        if (!dir) throw new Error("Expected an output folder");
        const read = (name: string) => readFileSync(join(dir, name));
        const files = readdirSync(dir, { recursive: true, withFileTypes: true })
          .filter((entry) => entry.isFile())
          .map((entry) => join(entry.parentPath, entry.name).slice(dir.length + 1).replaceAll("\\", "/"))
          .filter((name) => !skipped.test(name))
          .sort();
        const list = files.map((name) =>
          name === "index.html" ? [base, null] : [`${base}${name}`, `sha256-${createHash("sha256").update(read(name)).digest("base64")}`],
        );
        const worker = read("sw.js").toString();
        // Headers are saved with the page, so a change to them needs a new version as well.
        const version = createHash("sha256").update(JSON.stringify(list)).update(read("index.html")).update(read("_headers")).update(worker);
        const filled = worker
          .replace('"__VERSION__"', () => JSON.stringify(version.digest("hex").slice(0, 12)))
          .replace('"__FILES__"', () => JSON.stringify(list));
        if (filled.includes("__VERSION__") || filled.includes("__FILES__")) throw new Error("sw.js has no place for the file list");
        writeFileSync(join(dir, "sw.js"), filled);
      },
    },
  };
}

/** GitHub Pages can't send headers or answer unknown addresses with the app, so the files do both. */
function pagesFiles(): Plugin {
  const headers = readFileSync("public/_headers", "utf8");
  const policy = /Content-Security-Policy: (.+)/.exec(headers)?.[1];
  if (!policy) throw new Error("Missing security policy");
  const allowed = ["https://generativelanguage.googleapis.com", "https://api.nal.usda.gov", "https://world.openfoodfacts.org"];
  // A page can't set frame-ancestors for itself.
  const content = `${policy.replace(/; frame-ancestors[^;]*/, "")}; connect-src 'self' ${allowed.join(" ")}`;
  return {
    name: "pages-files",
    apply: "build",
    transformIndexHtml: () => [
      { tag: "meta", attrs: { "http-equiv": "Content-Security-Policy", content }, injectTo: "head-prepend" },
      { tag: "meta", attrs: { name: "referrer", content: "no-referrer" }, injectTo: "head-prepend" },
    ],
    writeBundle: ({ dir }) => {
      if (dir) copyFileSync(join(dir, "index.html"), join(dir, "404.html"));
    },
  };
}

export default defineConfig(({ mode }) => {
  // `npm run build:pages` makes a version for GitHub Pages, which has no server and uses a folder.
  const pages = mode === "pages";
  const base = pages ? "/m/" : "/";
  // The Worker runtime is only needed to serve the app, not for unit tests.
  const server = !pages && !process.env.VITEST && cloudflare();
  return {
    base,
    plugins: [react(), tailwindcss(), offlineFiles(base), pages ? pagesFiles() : server],
    ...(pages && { build: { outDir: "dist-pages" } }),
    test: {
      include: ["tests/{unit,integration}/**/*.test.ts"],
      // A zone with daylight saving, so date bugs show up in tests.
      env: { TZ: "America/New_York" },
    },
  };
});
