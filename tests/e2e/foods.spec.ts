import { expect, test, type Page } from "@playwright/test";
import { FOODS } from "./foods";
import { openAdd, openApp, setOwnTargets, summary } from "./helpers";

test.beforeEach(async ({ page }) => {
  await page.route("/api/foods?**", (route) => route.fulfill({ json: { foods: FOODS } }));
  await openApp(page);
  await setOwnTargets(page);
  await openAdd(page);
});
const save = (page: Page) => page.getByRole("button", { name: "Save meal" }).click();

test("finds a food and logs a usual serving", async ({ page }) => {
  await page.getByLabel("Or say what you ate").fill("yogurt");
  await page.getByRole("button", { name: "Search foods" }).click();
  await expect(page.getByLabel("Food name")).toHaveValue("yogurt");
  await page.getByRole("button", { name: /Greek yogurt/ }).click();
  await expect(page.getByLabel("Calories")).toHaveValue("102");
  await page.getByRole("button", { name: "1 cup (240 g)" }).click();
  await expect(page.getByLabel("Calories")).toHaveValue("144");
  await page.getByRole("button", { name: "½ portion", exact: true }).click();
  await save(page);
  await expect(summary(page)).toContainText("72 eaten");
  await expect(page.getByRole("link", { name: /Greek yogurt/ })).toContainText("USDA database");
});

test("adds a found food to a meal being typed, and labels milliliters", async ({ page }) => {
  await page.getByRole("button", { name: "Type the numbers" }).click();
  await page.getByLabel("Name").fill("Toast");
  await page.getByLabel("Calories").fill("80");
  await page.getByRole("button", { name: "Find a food" }).click();
  await page.getByLabel("Food name").fill("yogurt");
  await page.getByRole("button", { name: /Yogurt drink/ }).click();
  await page.getByRole("region", { name: "Food 2" }).getByLabel("Amount").fill("200");
  await save(page);
  await expect(summary(page)).toContainText("220 eaten");
  await openAdd(page);
  await page.getByLabel("Or say what you ate").fill("yogurt");
  await expect(page.getByRole("button", { name: /Toast and Yogurt drink/ })).toContainText("1 serving + 200 ml");
});

test("a barcode with no calories asks for them", async ({ page }) => {
  await page.route("/api/barcode/*", (route) => route.fulfill({
    json: { hasCalories: false, food: { source: "open_food_facts", sourceId: "4006381333931", name: "Mystery bar", measure: "g", servings: [], per100g: {} } },
  }));
  await page.getByRole("button", { name: "Barcode" }).click();
  await page.getByLabel("Barcode number").fill("4006381333932");
  await page.getByRole("button", { name: "Look up number" }).click();
  await expect(page.getByText("has a wrong digit")).toBeVisible();
  await page.getByLabel("Barcode number").fill("4006381333931");
  await page.getByRole("button", { name: "Look up number" }).click();
  await expect(page.getByLabel("Name")).toHaveValue("Mystery bar");
  await expect(page.getByText("no calories for this product")).toBeVisible();
  await save(page);
  await expect(page.getByText("Enter the calories")).toBeVisible();
});

test("an unknown product leads somewhere useful", async ({ page }) => {
  await page.route("/api/barcode/*", (route) => route.fulfill({
    status: 404, json: { error: { code: "NOT_FOUND", message: "This product isn't in Open Food Facts yet.", retryable: false } },
  }));
  await page.getByRole("button", { name: "Barcode" }).click();
  await page.getByLabel("Barcode number").fill("4006381333931");
  await page.getByRole("button", { name: "Look up number" }).click();
  await expect(page.getByRole("alert")).toContainText("isn't in Open Food Facts yet");
  await page.getByRole("button", { name: "Search by name" }).click();
  await expect(page.getByLabel("Food name")).toBeVisible();
});
