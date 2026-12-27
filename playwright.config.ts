import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "tests/e2e",
  fullyParallel: true,
  workers: "100%",
  timeout: 20_000,
  expect: { timeout: 4_000 },
  forbidOnly: !!process.env.CI,
  reporter: "list",
  use: {
    ...devices["Desktop Chrome"],
    // The offline tests turn this on. Elsewhere it would hide requests from the tests.
    serviceWorkers: "block",
    actionTimeout: 4_000,
    baseURL: "http://localhost:4173",
    viewport: { width: 390, height: 844 },
    timezoneId: "America/New_York",
    trace: "retain-on-failure",
  },
  // Tests run against the production builds: run `npm run build` and `npm run build:pages` first.
  webServer: [
    { command: "npm run preview -- --port 4173 --strictPort", url: "http://localhost:4173", reuseExistingServer: !process.env.CI },
    // The version without a server, in a folder like on GitHub Pages. See website.spec.ts.
    { command: "npm run preview -- --mode pages --port 4174 --strictPort", url: "http://localhost:4174/m/", reuseExistingServer: !process.env.CI },
  ],
});
