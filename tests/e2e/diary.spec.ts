import { expect, test } from "@playwright/test";
import { fillFood, logFood, openApp, setOwnTargets, summary } from "./helpers";

test.beforeEach(async ({ page }) => {
  await openApp(page);
  await setOwnTargets(page);
});

test("tracks a full day and keeps it after a reload", async ({ page }) => {
  await expect(page.getByRole("heading", { name: "Nothing logged yet" })).toBeVisible();
  await logFood(page, { name: "Oatmeal", kcal: "350", macros: ["12", "60", "7"] });

  await page.getByRole("link", { name: "Add a meal" }).click();
  await page.getByText("Dinner", { exact: true }).click();
  await fillFood(page, { name: "Rice", grams: "150", kcal: "195", macros: ["4", "42", "0,5"] });
  await page.getByRole("button", { name: "Add another food" }).click();
  await fillFood(page, { name: "Chicken", grams: "120", kcal: "198", macros: ["37", "0", "4.3"] }, "Food 2");
  await expect(page.getByText("393 kcal")).toBeVisible();
  await page.getByRole("button", { name: "Save meal" }).click();

  // 350 + 195 + 198 = 743, and 12 + 4 + 37 = 53 g protein
  await expect(summary(page)).toContainText("1,257calories left");
  await expect(summary(page)).toContainText("743 eaten of 2,000");
  await expect(summary(page)).toContainText("53 of 120g");
  await expect(page.getByRole("region", { name: "Dinner" })).toContainText("Rice and Chicken");
  await page.reload();
  await expect(summary(page)).toContainText("1,257calories left");
});

test("rescales when the amount changes, without drifting", async ({ page }) => {
  await logFood(page, { name: "Pasta", grams: "70", kcal: "247", macros: ["9.1", "50", "1.1"] });
  await page.getByRole("link", { name: /Pasta/ }).click();
  const amount = page.getByLabel("Amount");
  await amount.fill("140");
  await expect(page.getByLabel("Calories")).toHaveValue("494");
  for (const step of ["3", "33", "0", "70"]) await amount.fill(step);
  await expect(page.getByLabel("Calories")).toHaveValue("247");
  await page.getByLabel("Calories").fill("260");
  await amount.fill("140");
  await expect(page.getByLabel("Calories")).toHaveValue("520");
  await page.getByRole("button", { name: "Save meal" }).click();
  await expect(summary(page)).toContainText("1,480calories left");
});

test("deletes a meal and undoes it", async ({ page }) => {
  await logFood(page, { name: "Banana", kcal: "105" });
  await page.getByRole("link", { name: /Banana/ }).click();
  await page.getByRole("button", { name: "Delete meal" }).click();
  await expect(page.getByRole("heading", { name: "Nothing logged yet" })).toBeVisible();
  await expect(summary(page)).toContainText("2,000calories left");
  await page.getByRole("button", { name: "Undo" }).click();
  await expect(page.getByRole("link", { name: /Banana/ })).toBeVisible();
  await expect(summary(page)).toContainText("1,895calories left");
});

test("shows going over, and says when macros are unknown", async ({ page }) => {
  await logFood(page, { name: "Party food", kcal: "2120" });
  await expect(summary(page)).toContainText("120calories over");
  await expect(summary(page)).toContainText("1 food has macros missing");
});

test("explains what to fix and guards unsaved work", async ({ page }) => {
  await page.getByRole("link", { name: "Add your first meal" }).click();
  await page.getByRole("button", { name: "Save meal" }).click();
  await expect(page.getByRole("alert")).toHaveText("Fix 2 fields to save this meal.");
  await expect(page.getByLabel("Name")).toBeFocused();
  await page.getByLabel("Name").fill("Toast");
  await page.getByRole("link", { name: "Diary" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.getByRole("button", { name: "Keep editing" }).click();
  await expect(page.getByLabel("Name")).toHaveValue("Toast");
  await page.goBack();
  await page.getByRole("button", { name: "Discard changes" }).click();
  await expect(page.getByRole("heading", { name: "Nothing logged yet" })).toBeVisible();
});

test("points out numbers that don't add up but still saves them", async ({ page }) => {
  await page.getByRole("link", { name: "Add your first meal" }).click();
  await fillFood(page, { name: "Beer", kcal: "150", macros: ["1", "12", "0"] });
  await expect(page.getByText(/calories don't match/)).toBeVisible();
  await page.getByLabel("Name").fill("");
  await expect(page.getByText("150 kcal")).toBeVisible();
  await page.getByLabel("Name").fill("Beer");
  await page.getByRole("button", { name: "Save meal" }).click();
  await expect(summary(page)).toContainText("150 eaten");
});

test("logs to past days and never to future ones", async ({ page }) => {
  await expect(page.getByRole("button", { name: /Sun 27/ })).toBeDisabled();
  await expect(page.getByRole("button", { name: "Next week" })).toBeDisabled();
  await page.getByRole("button", { name: /Fri 25/ }).click();
  await expect(page.getByRole("heading", { name: "Yesterday" })).toBeVisible();
  await logFood(page, { name: "Leftovers", kcal: "600" });
  await expect(page.getByRole("heading", { name: "Yesterday" })).toBeVisible();
  await page.getByRole("button", { name: /Sat 26 December, today$/ }).click();
  await expect(summary(page)).toContainText("2,000calories left");
  await expect(page.getByRole("button", { name: /Fri 25 December, has food logged/ })).toBeVisible();
});

test("changing targets leaves earlier days alone", async ({ page }) => {
  await page.clock.setFixedTime(new Date("2026-12-27T12:00:00-05:00"));
  await page.reload();
  await page.getByRole("link", { name: "Settings" }).click();
  await page.getByRole("link", { name: "Edit targets" }).click();
  await page.getByLabel("Calories a day").fill("1800");
  await page.getByRole("button", { name: "Save targets" }).click();
  await page.getByRole("link", { name: "Diary" }).click();
  await expect(summary(page)).toContainText("1,800calories left");
  await page.getByRole("button", { name: /Sat 26/ }).click();
  await expect(summary(page)).toContainText("2,000calories left");
});

test("handles a missing meal and an unknown page", async ({ page }) => {
  for (const path of ["/meal/nope", "/nope"]) {
    await page.goto(path);
    await expect(page.getByRole("heading", { name: "Page not found" })).toBeVisible();
  }
});
