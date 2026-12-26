import { describe, expect, it } from "vitest";
import { recentCorrections, repeatMeal, suggestMeals } from "../../src/domain/suggestions";
import type { FoodItem, Meal, Slot } from "../../src/domain/types";

let n = 0;
const food = (name: string, amount = 100, extra: Partial<FoodItem> = {}): FoodItem => ({
  id: String(n++), name, unit: "g", amount, basis: { kcal: 100 }, source: "manual", ...extra,
});
const meal = (localDate: string, slot: Slot, ...items: FoodItem[]): Meal => {
  const at = `${localDate}T12:00:00.000Z`;
  return { id: String(n++), localDate, slot, loggedAt: at, createdAt: at, updatedAt: at, name: items[0]?.name ?? "", items };
};
const names = (meals: Meal[]) => meals.map((m) => m.name);
const now = { localDate: "2026-12-26", slot: "breakfast" as const };

describe("log again", () => {
  it("prefers this meal slot, then habit and recency", () => {
    const history = [
      meal("2026-12-25", "dinner", food("Pizza")),
      meal("2026-12-24", "breakfast", food("Eggs")),
      meal("2026-12-23", "breakfast", food("Oats")),
      meal("2026-12-22", "breakfast", food("Oats")),
      meal("2026-10-01", "breakfast", food("Pancakes")),
    ];
    expect(names(suggestMeals(history, now))).toEqual(["Oats", "Eggs", "Pizza", "Pancakes"]);
    expect(names(suggestMeals(history, now, 2))).toEqual(["Oats", "Eggs"]);
  });

  it("merges the same foods in any order, but keeps different amounts apart", () => {
    const history = [
      meal("2026-12-25", "lunch", food("Rice"), food("Beans")),
      meal("2026-12-24", "lunch", food("beans "), food("rice")),
      meal("2026-12-23", "lunch", food("Rice", 200), food("Beans")),
    ];
    expect(suggestMeals(history, now)).toHaveLength(2);
  });

  it("hides what this slot already has, unless it is searched for", () => {
    const history = [meal("2026-12-26", "breakfast", food("Oats")), meal("2026-12-25", "breakfast", food("Oats"))];
    expect(suggestMeals(history, now)).toEqual([]);
    expect(names(suggestMeals(history, { ...now, query: "oa" }))).toEqual(["Oats"]);
    expect(suggestMeals(history, { ...now, query: "oat milk" })).toEqual([]);
    expect(names(suggestMeals(history, { ...now, slot: "snack" }))).toEqual(["Oats"]);
  });

  it("copies a meal without its photo, ids or estimate", () => {
    const original = { ...meal("2026-12-20", "lunch", food("Rice", 220, { source: "ai_photo", estimate: { name: "Rice", amount: 150 } })), photoId: "p" };
    const copy = repeatMeal(original, { ...now, loggedAt: "2026-12-26T13:00:00.000Z", now: "2026-12-26T13:00:00.000Z" });
    expect(copy).toMatchObject({ localDate: "2026-12-26", slot: "breakfast", name: "Rice" });
    expect(copy.photoId).toBeUndefined();
    expect(copy.items[0]).toMatchObject({ amount: 220, source: "ai_photo" });
    expect(copy.items[0]?.estimate).toBeUndefined();
    expect(copy.items[0]?.id).not.toBe(original.items[0]?.id);
  });
});

it("collects the newest real corrections only", () => {
  const ai = (name: string, estimated: number, actual: number, source: FoodItem["source"] = "ai_photo") =>
    food(name, actual, { source, estimate: { name, amount: estimated } });
  const history = [
    meal("2026-12-20", "lunch", ai("Rice", 150, 300), ai("Peas", 80, 82)),
    meal("2026-12-25", "lunch", ai("rice", 150, 220), ai("Eggs", 100, 50, "demo"), food("Bread")),
  ];
  expect(recentCorrections(history)).toEqual([{ name: "rice", estimatedGrams: 150, actualGrams: 220 }]);
});
