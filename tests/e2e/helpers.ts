import { expect, type Page } from "@playwright/test";

/** Every test starts at midday on Saturday, December 26, 2026 in New York. */
export async function openApp(page: Page, path = "/") {
  await page.clock.setFixedTime(new Date("2026-12-26T12:00:00-05:00"));
  await page.goto(path);
}

export const next = (page: Page) => page.getByRole("button", { name: "Continue" }).click();

interface Answers {
  goal?: string;
  birthDate?: string;
  sex?: string;
  height?: string;
  weight?: string;
  activity?: string;
  rate?: string;
  safety?: string;
}

/** Answers every question and stops on the plan. Defaults to the first example in the spec. */
export async function answerQuestions(page: Page, answers: Answers = {}) {
  const a = {
    goal: "Stay the same", birthDate: "1996-01-01", sex: "Male", height: "180", weight: "80",
    activity: "Moderately active", rate: "", safety: "None of these", ...answers,
  };
  await page.getByRole("radio", { name: a.goal }).check();
  await next(page);
  await page.getByLabel("Date of birth").fill(a.birthDate);
  await next(page);
  await page.getByRole("radio", { name: a.sex, exact: true }).check();
  await next(page);
  await page.getByLabel("Height").fill(a.height);
  await next(page);
  await page.getByLabel("Weight").fill(a.weight);
  await next(page);
  await page.getByRole("radio", { name: a.activity }).check();
  await next(page);
  if (a.rate) {
    await page.getByRole("radio", { name: a.rate }).check();
    await next(page);
  }
  await page.getByRole("radio", { name: a.safety }).check();
  await next(page);
  await expect(page.getByRole("heading", { name: "Your daily plan" })).toBeVisible();
}

export async function setOwnTargets(page: Page, kcal = "2000") {
  await page.getByRole("link", { name: "Skip and enter my own targets" }).click();
  await page.getByLabel("Calories a day").fill(kcal);
  await page.getByLabel("Protein").fill("120");
  await page.getByLabel("Carbs").fill("230");
  await page.getByLabel("Fat").fill("67");
  await page.getByRole("button", { name: "Start my diary" }).click();
  await expect(page.getByRole("heading", { name: "Today" })).toBeVisible();
}

interface Food {
  name: string;
  kcal: string;
  grams?: string;
  macros?: [string, string, string];
}

export async function fillFood(page: Page, food: Food, card = "Food") {
  const section = page.getByRole("region", { name: card, exact: true });
  await section.getByLabel("Name").fill(food.name);
  if (food.grams) {
    await section.getByText("Grams").click();
    await section.getByLabel("Amount").fill(food.grams);
  }
  await section.getByLabel("Calories").fill(food.kcal);
  if (food.macros) {
    await section.getByLabel("Protein").fill(food.macros[0]);
    await section.getByLabel("Carbs").fill(food.macros[1]);
    await section.getByLabel("Fat").fill(food.macros[2]);
  }
}

export async function openAdd(page: Page) {
  await page.getByRole("link", { name: /^Add (a|your first) meal$/ }).click();
  await expect(page.getByRole("heading", { name: "Add a meal" })).toBeVisible();
}

export async function openTyping(page: Page) {
  await openAdd(page);
  await page.getByRole("button", { name: "Type the numbers" }).click();
}

export async function logFood(page: Page, food: Food) {
  await openTyping(page);
  await fillFood(page, food);
  await page.getByRole("button", { name: "Save meal" }).click();
  await expect(page.getByRole("link", { name: new RegExp(food.name) })).toBeVisible();
}

export const summary = (page: Page) => page.getByRole("region", { name: "Day summary" });
