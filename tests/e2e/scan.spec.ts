import { expect, test } from "@playwright/test";
import { FOODS } from "./foods";
import { openAdd, openApp, setOwnTargets } from "./helpers";

// A simulated camera that shows a real EAN-13 barcode.
test.use({
  permissions: ["camera"],
  launchOptions: {
    args: ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--use-file-for-fake-video-capture=tests/fixtures/barcode.mjpeg"],
  },
});

test("scans a barcode, using only this app's own files", async ({ page, baseURL }) => {
  const elsewhere: string[] = [];
  page.on("request", (request) => {
    if (/^http/.test(request.url()) && !request.url().startsWith(baseURL ?? "")) elsewhere.push(request.url());
  });
  await page.route("/api/barcode/4006381333931", (route) =>
    route.fulfill({ json: { hasCalories: true, food: { ...FOODS[0], source: "open_food_facts" } } }));
  await openApp(page);
  await setOwnTargets(page);
  await openAdd(page);
  await page.getByRole("button", { name: "Barcode" }).click();
  await expect(page.getByLabel("Name")).toHaveValue("Greek yogurt, plain", { timeout: 15_000 });
  expect(elsewhere).toEqual([]);
});
