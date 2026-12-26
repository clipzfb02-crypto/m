import { expect, it } from "vitest";
import { mealsToCsv } from "../../src/domain/csv";
import { manualItem } from "../../src/domain/nutrition";
import type { FoodItem, Meal } from "../../src/domain/types";

const labels = {
  slot: { breakfast: "Breakfast", lunch: "Lunch", dinner: "Dinner", snack: "Snack" },
  source: { ai_photo: "AI estimate", ai_text: "AI estimate", usda: "USDA", open_food_facts: "Open Food Facts", manual: "Typed by you", demo: "Demo data" },
};
const meal = (items: FoodItem[], loggedAt = "2026-12-25T17:05:00.000Z", localDate = "2026-12-25"): Meal =>
  ({ id: loggedAt, localDate, slot: "lunch", name: "Lunch", loggedAt, createdAt: loggedAt, updatedAt: loggedAt, items });
const food = (name: string) => manualItem({ id: "i", name, unit: "serving", amount: 1 }, { kcal: 100 });
const rows = (meals: Meal[]) => mealsToCsv(meals, labels).split("\r\n").slice(1, -1);
const foodCell = (name: string) => rows([meal([food(name)])]).join("\r\n").slice("2026-12-25,12:05,Lunch,".length, -",1,serving,100,,,,Typed by you".length);

it("writes one row per food, oldest first, in local time", () => {
  const rice = manualItem({ id: "r", name: "Rice", unit: "g", amount: 150 }, { kcal: 195, proteinG: 4.05, carbsG: 42, fatG: 0 });
  const late = meal([rice, { ...food("Egg"), source: "demo" }]);
  const early = meal([food("Tea")], "2026-12-24T13:00:00.000Z", "2026-12-24");
  expect(mealsToCsv([late, early], labels)).toBe(
    "Date,Time,Meal,Food,Amount,Unit,Calories (kcal),Protein (g),Carbs (g),Fat (g),Source\r\n" +
      "2026-12-24,08:00,Lunch,Tea,1,serving,100,,,,Typed by you\r\n" +
      "2026-12-25,12:05,Lunch,Rice,150,g,195,4.05,42,0,Typed by you\r\n" +
      "2026-12-25,12:05,Lunch,Egg,1,serving,100,,,,Demo data\r\n",
  );
});

it("quotes commas, quotes and line breaks", () => {
  expect(foodCell("Rice, fried")).toBe('"Rice, fried"');
  expect(foodCell('12" pizza')).toBe('"12"" pizza"');
  expect(foodCell("Soup\nBread")).toBe('"Soup\nBread"');
});

it("stops text from running as a formula", () => {
  for (const start of ["=", "+", "-", "@"]) expect(foodCell(`${start}1+1`)).toBe(`'${start}1+1`);
  expect(foodCell("\t=1+1")).toBe('"\'\t=1+1"');
  expect(foodCell("\r=1+1")).toBe('"\'\r=1+1"');
  expect(foodCell('=HYPERLINK("http://x","y")')).toBe('"\'=HYPERLINK(""http://x"",""y"")"');
  expect(foodCell("Half-fat milk")).toBe("Half-fat milk");
});
