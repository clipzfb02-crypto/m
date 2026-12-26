import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "tests/e2e",
  fullyParallel: true,
  workers: "75%",
  timeout: 20_000,
  expect: { timeout: 4_000 },
  forbidOnly: !!process.env.CI,
  reporter: "list",
  use: {
    ...devices["Desktop Chrome"],
    actionTimeout: 4_000,
    baseURL: "http://localhost:4173",
    viewport: { width: 390, height: 844 },
    timezoneId: "America/New_York",
    trace: "retain-on-failure",
  },
  // Tests run against the production build: run `npm run build` first.
  webServer: {
    command: "npm run preview -- --port 4173 --strictPort",
    url: "http://localhost:4173",
    reuseExistingServer: !process.env.CI,
  },
});
