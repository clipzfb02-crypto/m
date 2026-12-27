import { createHash } from "node:crypto";
import { readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { cloudflare } from "@cloudflare/vite-plugin";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import type { Plugin } from "vite";
import { defineConfig } from "vitest/config";

/** Tells the service worker (public/sw.js) which files this build produced. */
function offlineFiles(): Plugin {
  // Large and only needed for some features, so .wasm is saved the first time it is used.
  const skipped = /(^|\/)(sw\.js|_headers|_redirects|wrangler\.json|\.[^/]+)$|\.(map|wasm)$/;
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
          name === "index.html" ? ["/", null] : [`/${name}`, `sha256-${createHash("sha256").update(read(name)).digest("base64")}`],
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

export default defineConfig({
  // The Worker runtime is only needed to serve the app, not for unit tests.
  plugins: [react(), tailwindcss(), offlineFiles(), !process.env.VITEST && cloudflare()],
  test: {
    include: ["tests/{unit,integration}/**/*.test.ts"],
    // A zone with daylight saving, so date bugs show up in tests.
    env: { TZ: "America/New_York" },
  },
});
