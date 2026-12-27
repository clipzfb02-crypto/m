import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { DEMO_ESTIMATE } from "../../worker/demo";
import { logFood, openAdd, openApp, setOwnTargets, summary } from "./helpers";

// The version for GitHub Pages: no server, and in a folder.
test.use({ baseURL: "http://localhost:4174/m/" });

const GEMINI = "https://generativelanguage.googleapis.com/**";
const cors = { "Access-Control-Allow-Origin": "*" };

async function start(page: Page) {
  await openApp(page, "./");
  await setOwnTargets(page);
}

test("estimates a meal with the person's own AI key", async ({ page }) => {
  const keys: (string | undefined)[] = [];
  await page.route(GEMINI, (route) => {
    const headers = route.request().headers();
    // Google refuses browser requests that carry this header.
    expect(headers["api-revision"]).toBeUndefined();
    keys.push(headers["x-goog-api-key"]);
    if (headers["x-goog-api-key"] !== "good-key") return route.fulfill({ status: 400, headers: cors, json: [{ error: {} }] });
    const text = JSON.stringify(DEMO_ESTIMATE);
    return route.fulfill({ headers: cors, json: { steps: [{ type: "model_output", content: [{ type: "text", text }] }] } });
  });
  await start(page);
  await openAdd(page);
  await expect(page.getByText("Demo mode.")).toHaveCount(0);
  await page.locator("input[type=file]").first().setInputFiles("tests/fixtures/meal.jpg");
  await page.getByRole("button", { name: "I'm 18 or older and I agree" }).click();

  await expect(page.getByRole("heading", { name: "Add your free AI key" })).toBeVisible();
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations.map((v) => v.id)).toEqual([]);
  await page.getByLabel("Google AI key").fill("bad-key");
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByRole("alert")).toContainText("Google didn't accept the request");
  await page.getByLabel("Google AI key").fill("good-key");
  await page.getByRole("button", { name: "Continue" }).click();

  await expect(page.getByRole("heading", { name: "Check your meal" })).toBeVisible();
  await page.getByRole("button", { name: "Save meal" }).click();
  await expect(page.getByRole("link", { name: /Fried eggs/ })).toBeVisible();
  expect(keys).toEqual(["bad-key", "good-key"]);
});

test("looks up foods without a server", async ({ page }) => {
  await page.route("https://api.nal.usda.gov/**", (route) =>
    route.fulfill({
      headers: cors,
      json: { foods: [{ fdcId: 1, description: "Oatmeal", dataType: "SR Legacy", foodNutrients: [{ nutrientNumber: "208", value: 71 }] }] },
    }));
  await start(page);
  await openAdd(page);
  await page.getByRole("button", { name: "Search foods" }).click();
  await page.getByLabel("Food name").fill("oatmeal");
  await page.getByRole("button", { name: /Oatmeal/ }).click();
  await expect(page.getByLabel("Name")).toHaveValue("Oatmeal");
});

test("deleting everything starts again in the same folder", async ({ page }) => {
  await start(page);
  await page.getByRole("link", { name: "Settings" }).click();
  await page.getByRole("button", { name: "Delete everything…" }).click();
  await page.getByLabel("Type DELETE to confirm").fill("DELETE");
  await page.getByRole("button", { name: "Delete everything", exact: true }).click();
  await expect(page.getByRole("heading", { name: "What's your goal?" })).toBeVisible();
  expect(page.url()).toContain("/m/");
});

test.describe("offline", () => {
  test.use({ serviceWorkers: "allow" });

  test("the app opens in its folder and logs a meal without a connection", async ({ page, context }) => {
    await start(page);
    await page.evaluate(() => navigator.serviceWorker.ready);
    await page.reload();
    await context.setOffline(true);
    await page.reload();
    await logFood(page, { name: "Porridge", kcal: "300" });
    expect(new URL(page.url()).pathname).toBe("/m/");
    await page.reload();
    await expect(summary(page)).toContainText("300 eaten");
  });
});
