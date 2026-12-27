import { expect, test, type Page, type Route } from "@playwright/test";
import { answerQuestions, logFood, openAdd, openApp, openTyping, setOwnTargets, summary } from "./helpers";
import { DEMO_ESTIMATE } from "../../worker/demo";

const PHOTO = "tests/fixtures/meal.jpg";
const review = (page: Page) => page.getByRole("heading", { name: "Check your meal" });
const food = (page: Page, name: string) => page.getByRole("region", { name, exact: true });

test.beforeEach(async ({ page }) => {
  await openApp(page);
  await setOwnTargets(page);
});

test("photo to saved meal: one tap for the camera, one to save", async ({ page }) => {
  const chooser = page.waitForEvent("filechooser");
  await page.getByRole("button", { name: "Take a photo of a meal" }).click();
  await (await chooser).setFiles(PHOTO);
  await expect(review(page)).toBeVisible();
  // 196 + 174 + 72 = 442
  await expect(page.getByText("About 442 kcal")).toBeVisible();
  await expect(page.getByText("Could be 357 to 601.")).toBeVisible();
  await expect(page.getByText(/sample foods, not an estimate/)).toBeVisible();
  await page.getByRole("button", { name: "Save meal" }).click();
  await expect(summary(page)).toContainText("1,558calories left");
  const row = page.getByRole("link", { name: /Fried eggs, Toast and 1 more/ });
  await expect(row).toContainText("Demo data");
  await expect(row.locator("img")).toBeVisible();
  await row.click();
  await expect(page.getByRole("img", { name: "Your meal" })).toBeVisible();
});

test("questions and portions change the numbers without another request", async ({ page }) => {
  let requests = 0;
  await page.route("/api/analyze", (route) => { requests += 1; return route.continue(); });
  await openAdd(page);
  await page.getByLabel("Or say what you ate").fill("Two eggs and toast with butter");
  await page.getByRole("button", { name: "Estimate this" }).click();
  await page.getByRole("button", { name: "1 tablespoon oil" }).click();
  await expect(page.getByText("About 561 kcal")).toBeVisible();
  await expect(food(page, "Cooking oil")).toBeVisible();
  await page.getByRole("button", { name: "No added oil" }).click();
  await expect(food(page, "Cooking oil")).toHaveCount(0);
  await food(page, "Fried eggs").getByRole("button", { name: "½ portion", exact: true }).click();
  await expect(page.getByText("About 344 kcal")).toBeVisible();
  await food(page, "Toast").getByRole("button", { name: /edit/ }).click();
  await page.getByLabel("Calories").fill("150");
  await expect(page.getByText("About 320 kcal")).toBeVisible();
  expect(requests).toBe(1);
  await page.getByLabel("Something missing?").fill("cheese inside");
  await page.getByRole("button", { name: "Estimate again" }).click();
  await expect(page.getByText("About 442 kcal")).toBeVisible();
  expect(requests).toBe(2);
});

test("logs a past meal in two taps, with undo", async ({ page }) => {
  await logFood(page, { name: "Porridge", kcal: "300" });
  await page.clock.setFixedTime(new Date("2026-12-27T12:00:00-05:00"));
  await page.reload();
  await openAdd(page);
  await page.getByRole("button", { name: /Porridge/ }).click();
  await expect(summary(page)).toContainText("300 eaten");
  await page.getByRole("button", { name: "Undo", exact: true }).click();
  await expect(summary(page)).toContainText("0 eaten");
});

test("typing finds past meals", async ({ page }) => {
  await logFood(page, { name: "Porridge", kcal: "300" });
  await logFood(page, { name: "Banana", kcal: "105" });
  await openAdd(page);
  await page.getByLabel("Or say what you ate").fill("porr");
  await expect(page.getByRole("heading", { name: "From your diary" })).toBeVisible();
  await expect(page.getByRole("button", { name: /Porridge/ })).toBeVisible();
  await expect(page.getByRole("button", { name: /Banana/ })).toHaveCount(0);
});

test("a double tap on Save logs one meal", async ({ page }) => {
  await openTyping(page);
  await page.getByLabel("Name").fill("Tea");
  await page.getByLabel("Calories").fill("10");
  await page.getByRole("button", { name: "Save meal" }).dblclick();
  await expect(summary(page)).toContainText("10 eaten");
});

test("photos can be left out, and Undo brings a deleted photo back", async ({ page }) => {
  const addPhoto = async () => {
    await expect(page.getByRole("heading", { name: "Today" })).toBeVisible();
    await page.locator("input[type=file]").first().setInputFiles(PHOTO);
    await page.getByRole("button", { name: "Save meal" }).click();
    await expect(summary(page)).toBeVisible();
  };
  await addPhoto();
  await page.getByRole("link", { name: /Fried eggs/ }).click();
  await page.getByRole("button", { name: "Delete meal" }).click();
  await page.getByRole("button", { name: "Undo", exact: true }).click();
  await expect(page.getByRole("link", { name: /Fried eggs/ }).locator("img")).toBeVisible();
  await page.getByRole("link", { name: "Settings" }).click();
  await page.getByLabel("Keep meal photos").uncheck();
  await page.getByRole("link", { name: "Diary" }).click();
  await addPhoto();
  await expect(page.getByRole("link", { name: /Fried eggs/ })).toHaveCount(2);
  await expect(page.getByRole("link", { name: /Fried eggs/ }).locator("img")).toHaveCount(1);
});

test("a failure keeps the photo and offers a way forward", async ({ page }) => {
  await page.route("/api/analyze", (route) => route.fulfill({
    status: 504, json: { error: { code: "TIMEOUT", message: "The estimate took too long. Try again.", retryable: true } },
  }));
  await page.locator("input[type=file]").first().setInputFiles(PHOTO);
  await expect(page.getByRole("alert")).toHaveText("The estimate took too long. Try again. Your photo is still here.");
  await expect(page.getByRole("img", { name: "Your meal" })).toBeVisible();
  await page.unroute("/api/analyze");
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(review(page)).toBeVisible();
});

test("handles no food, no connection and unreadable files", async ({ page }) => {
  const send = async () => {
    await page.getByLabel("Or say what you ate").fill("a chair");
    await page.getByRole("button", { name: "Estimate this" }).click();
  };
  await openAdd(page);
  await page.route("/api/analyze", (route) => route.fulfill({ json: { estimate: { isFood: false, items: [], questions: [] } } }));
  await send();
  await expect(page.getByRole("alert")).toContainText("No food was found");
  await page.getByRole("button", { name: "Start over" }).click();
  await expect(page.getByLabel("Or say what you ate")).toHaveValue("a chair");
  await page.route("/api/**", (route) => route.abort());
  await send();
  await expect(page.getByRole("alert")).toContainText("You seem to be offline");
  await page.getByRole("button", { name: "Start over" }).click();
  await page.locator("input[type=file]").first().setInputFiles({ name: "x.jpg", mimeType: "image/jpeg", buffer: Buffer.from("nope") });
  await expect(page.getByRole("alert")).toContainText("couldn't be opened");
  await page.getByRole("button", { name: "Type the numbers" }).click();
  await expect(page.getByLabel("Calories")).toBeVisible();
});

test("ignores an answer that arrives after cancelling", async ({ page }) => {
  let held: Route | undefined;
  await page.route("/api/analyze", (route) => { held = route; });
  await page.locator("input[type=file]").first().setInputFiles(PHOTO);
  await expect(page.getByRole("heading", { name: "Estimating…" })).toBeVisible();
  await expect.poll(() => held !== undefined).toBe(true);
  await page.getByRole("button", { name: "Cancel" }).click();
  await held?.fulfill({ json: { estimate: DEMO_ESTIMATE } }).catch(() => undefined);
  await expect(page.getByRole("heading", { name: "Add a meal" })).toBeVisible();
  await page.waitForTimeout(200);
  await expect(review(page)).toHaveCount(0);
});

test.describe("with a live provider", () => {
  test.beforeEach(async ({ page }) => {
    await page.route("/api/status", (route) => route.fulfill({ json: { provider: "gemini", providerName: "Google Gemini", needsCode: true } }));
  });

  test("asks for consent and the code before sending anything", async ({ page }) => {
    const codes: (string | undefined)[] = [];
    await page.route("/api/analyze", (route) => {
      const code = route.request().headers()["x-access-code"];
      codes.push(code);
      return code === "right"
        ? route.fulfill({ json: { estimate: DEMO_ESTIMATE } })
        : route.fulfill({ status: 401, json: { error: { code: "CODE_REQUIRED", message: "That access code isn't right.", retryable: false } } });
    });
    await page.locator("input[type=file]").first().setInputFiles(PHOTO);
    await expect(page.getByRole("heading", { name: "Send this to Google Gemini?" })).toBeVisible();
    await page.getByRole("button", { name: /I agree/ }).click();
    expect(codes).toEqual([]);
    await page.getByLabel("Access code").fill("wrong");
    await page.getByRole("button", { name: "Continue" }).click();
    await expect(page.getByRole("alert")).toHaveText("That access code isn't right.");
    await page.getByLabel("Access code").fill("right");
    await page.getByRole("button", { name: "Continue" }).click();
    await expect(review(page)).toBeVisible();
    await expect(page.getByText(/sample foods/)).toHaveCount(0);
    await page.getByRole("button", { name: "Save meal" }).click();
    await expect(page.getByRole("link", { name: /Fried eggs/ })).toContainText("AI estimate");
    await page.getByRole("link", { name: "Settings" }).click();
    await page.getByRole("button", { name: "Stop sending to Google Gemini" }).click();
    await expect(page.getByText("Nothing is sent to an AI service until you agree")).toBeVisible();
  });

  test("is not offered to someone under 18", async ({ page }) => {
    await page.getByRole("link", { name: "Settings" }).click();
    await page.getByRole("button", { name: "Calculate a plan for me" }).click();
    await answerQuestions(page, { birthDate: "2010-01-01" });
    for (const [label, value] of [["Calories a day", "2200"], ["Protein", "100"], ["Carbs", "300"], ["Fat", "70"]] as const) {
      await page.getByLabel(label).fill(value);
    }
    await page.getByRole("button", { name: "Use these targets" }).click();
    await page.locator("input[type=file]").first().setInputFiles(PHOTO);
    await expect(page.getByRole("alert")).toContainText("aged 18 or older");
    await expect(page.getByRole("button", { name: "Try again" })).toHaveCount(0);
  });
});
