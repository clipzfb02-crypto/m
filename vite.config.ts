import { cloudflare } from "@cloudflare/vite-plugin";
import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  // The Worker runtime is only needed to serve the app, not for unit tests.
  plugins: [react(), tailwindcss(), !process.env.VITEST && cloudflare()],
  test: {
    include: ["tests/{unit,integration}/**/*.test.ts"],
    // A zone with daylight saving, so date bugs show up in tests.
    env: { TZ: "America/New_York" },
  },
});
