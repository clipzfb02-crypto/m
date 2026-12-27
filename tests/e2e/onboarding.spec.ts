import { expect, test } from "@playwright/test";
import { answerQuestions, next, openApp, setOwnTargets, summary } from "./helpers";

test("calculates the reference target and starts the diary", async ({ page }) => {
  await openApp(page);
  await answerQuestions(page);
  await expect(page.getByText("2,759").first()).toBeVisible();
  await page.getByText("How this was calculated").click();
  await expect(page.getByText("1,780 kcal")).toBeVisible();
  await page.getByRole("button", { name: "Use this plan" }).click();
  await expect(summary(page)).toContainText("2,759calories left");
  await expect(page).toHaveURL("/");
});

test("plans weight loss at the chosen pace, and lets the numbers be changed", async ({ page }) => {
  await openApp(page);
  await answerQuestions(page, { goal: "Lose weight", rate: "0.5 kg" });
  await expect(page.getByText("2,209").first()).toBeVisible();
  await page.getByRole("button", { name: "Change the numbers" }).click();
  await page.getByLabel("Calories a day").fill("2100");
  await page.getByRole("button", { name: "Use these targets" }).click();
  await expect(summary(page)).toContainText("2,100calories left");
});

test("only offers safe paces, and explains the calorie floor", async ({ page }) => {
  await openApp(page);
  await answerQuestions(page, {
    goal: "Lose weight", birthDate: "1966-01-01", sex: "Female", height: "160", weight: "60",
    activity: "Mostly sitting", rate: "0.5 kg",
  });
  await expect(page.getByText("1,200", { exact: true })).toBeVisible();
  await expect(page.getByText(/won't suggest less than 1,200/)).toBeVisible();
  await page.getByRole("link", { name: "Back" }).click();
  await page.getByRole("link", { name: "Back" }).click();
  await expect(page.getByRole("radio")).toHaveCount(2);
});

for (const [name, answers, message] of [
  ["under 18", { birthDate: "2010-01-01" }, /only for adults/],
  ["a health condition", { safety: "One or more" }, /isn't right for your situation/],
  ["being underweight and wanting to lose", { goal: "Lose weight", weight: "55", rate: "0.25 kg" }, /won't plan weight loss/],
] as const) {
  test(`makes no plan for ${name}`, async ({ page }) => {
    await openApp(page);
    await answerQuestions(page, answers);
    await expect(page.getByText(message)).toBeVisible();
    await expect(page.getByRole("button", { name: "Use this plan" })).toHaveCount(0);
    await expect(page.getByLabel("Calories a day")).toHaveValue("");
  });
}

test("remembers answers after a reload, and explains missing ones", async ({ page }) => {
  await openApp(page);
  await next(page);
  await expect(page.getByRole("alert")).toHaveText("Choose a goal");
  await page.getByRole("radio", { name: "Gain weight" }).check();
  await next(page);
  await page.getByLabel("Date of birth").fill("1996-01-01");
  await next(page);
  await page.reload();
  await expect(page.getByRole("heading", { name: "Which formula" })).toBeVisible();
  await page.goBack();
  await expect(page.getByLabel("Date of birth")).toHaveValue("1996-01-01");
  await page.goto("/welcome/plan");
  await expect(page.getByRole("heading", { name: "Which formula" })).toBeVisible();
});

test("converts US units", async ({ page }) => {
  await openApp(page);
  await page.getByRole("radio", { name: "Stay the same" }).check();
  await next(page);
  await page.getByLabel("Date of birth").fill("1996-01-01");
  await next(page);
  await page.getByRole("radio", { name: "Male", exact: true }).check();
  await next(page);
  await page.getByLabel("Height").fill("180");
  await page.getByText("US (lb, ft)").click();
  await expect(page.getByLabel("Feet")).toHaveValue("5");
  await expect(page.getByLabel("Inches")).toHaveValue("11");
  await page.getByLabel("Inches").fill("12");
  await next(page);
  await expect(page.getByText("Enter 3 ft 4 in to 8 ft 2 in")).toBeVisible();
  await page.getByLabel("Inches").fill("11");
  await next(page);
  await page.getByLabel("Weight").fill("176.4");
  await page.getByText("Metric (kg, cm)").click();
  await expect(page.getByLabel("Weight")).toHaveValue("80");
});

test("can be skipped, then calculated later from settings", async ({ page }) => {
  await openApp(page);
  await setOwnTargets(page);
  await expect(summary(page)).toContainText("2,000calories left");
  await page.getByRole("link", { name: "Settings" }).click();
  await page.getByRole("button", { name: "Calculate a plan for me" }).click();
  await answerQuestions(page);
  await page.getByRole("button", { name: "Use this plan" }).click();
  await expect(summary(page)).toContainText("2,759calories left");
});
