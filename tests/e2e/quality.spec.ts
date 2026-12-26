import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";
import { answerQuestions, logFood, openAdd, openApp } from "./helpers";
import { FOODS } from "./foods";

/** Visits each kind of screen with real content on it. */
async function eachScreen(page: Page, check: (name: string) => Promise<void>) {
  await openApp(page);
  await expect(page.getByRole("heading", { name: "What's your goal?" })).toBeVisible();
  await check("goal");
  await answerQuestions(page);
  await check("plan");
  await page.getByRole("button", { name: "Use this plan" }).click();
  await expect(page.getByRole("heading", { name: "Nothing logged yet" })).toBeVisible();
  await check("home-empty");
  await logFood(page, { name: "Chicken burrito bowl with extra guacamole", grams: "450", kcal: "780", macros: ["42", "85", "30"] });
  await logFood(page, { name: "Apple", kcal: "95" });
  await check("home");
  await page.getByRole("link", { name: /burrito/ }).click();
  await expect(page.getByLabel("Name")).toBeVisible();
  await check("meal");
  await page.getByLabel("Name").fill("");
  await page.getByRole("button", { name: "Save meal" }).click();
  await check("meal-errors");
  await page.getByRole("link", { name: "Diary" }).click();
  await page.getByRole("button", { name: "Discard changes" }).click();
  await openAdd(page);
  await expect(page.getByText("Demo mode.")).toBeVisible();
  await check("add");
  await page.route("/api/foods?**", (route) => route.fulfill({ json: { foods: FOODS } }));
  await page.getByRole("button", { name: "Search foods" }).click();
  await page.getByLabel("Food name").fill("yogurt");
  await expect(page.getByText("2 foods found")).toBeVisible();
  await check("search");
  await page.getByRole("button", { name: /Greek yogurt/ }).click();
  await expect(page.getByRole("group", { name: "Usual servings" })).toBeVisible();
  await check("picked");
  await page.getByRole("link", { name: "Diary" }).click();
  await openAdd(page);
  await page.locator("input[type=file]").first().setInputFiles("tests/fixtures/meal.jpg");
  await expect(page.getByRole("heading", { name: "Check your meal" })).toBeVisible();
  await page.getByRole("button", { name: "1 teaspoon oil" }).click();
  await check("review");
  await page.getByRole("button", { name: "Save meal" }).click();
  await expect(page.getByRole("link", { name: /Fried eggs/ }).locator("img")).toBeVisible();
  await check("home-photo");
  await page.getByRole("button", { name: /^\+\d+ (ml|fl oz)$/ }).first().click();
  await page.getByRole("link", { name: "Progress" }).click();
  await expect(page.getByRole("heading", { name: "Logging streak" })).toBeVisible();
  await check("progress");
  await page.getByRole("link", { name: "Diary" }).click();
  await page.getByRole("link", { name: "Settings" }).click();
  await expect(page.getByRole("heading", { name: "Appearance" })).toBeVisible();
  await check("settings");
}

for (const colorScheme of ["light", "dark"] as const) {
  test(`has no detectable accessibility problems in ${colorScheme} mode`, async ({ page }) => {
    await page.emulateMedia({ colorScheme, reducedMotion: "reduce" });
    await eachScreen(page, async (name) => {
      const { violations } = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
        .analyze();
      const found = violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`);
      expect.soft(found, name).toEqual([]);
      const shots = process.env.SCREENSHOT_DIR;
      if (shots) await page.screenshot({ path: `${shots}/${name}-${colorScheme}.png`, fullPage: ["review", "settings", "add"].includes(name) });
    });
  });
}

for (const width of [320, 768, 1280]) {
  test(`fits a ${width}px wide screen`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    await eachScreen(page, async (name) => {
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect.soft(overflow, name).toBeLessThanOrEqual(0);
      if (name === "meal") {
        const clipped = await page.locator('input[inputmode="decimal"]').evaluateAll((inputs) =>
          inputs.filter((input) => input.scrollWidth > input.clientWidth).map((input) => (input as HTMLInputElement).value));
        expect.soft(clipped, "numbers cut off").toEqual([]);
      }
      const shots = process.env.SCREENSHOT_DIR;
      if (shots) await page.screenshot({ path: `${shots}/${name}-${width}.png` });
    });
  });
}

test("remembers the chosen theme", async ({ page }) => {
  await openApp(page);
  await answerQuestions(page);
  await page.getByRole("button", { name: "Use this plan" }).click();
  await page.getByRole("link", { name: "Settings" }).click();
  await page.getByText("Dark", { exact: true }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(page.getByRole("radio", { name: "Dark" })).toBeChecked();
});
