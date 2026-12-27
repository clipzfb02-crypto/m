import type { FoodItem, Meal, Nutrients, Targets } from "./types";

export const MACROS = ["proteinG", "carbsG", "fatG"] as const;
export type Macro = (typeof MACROS)[number];

function scale(nutrients: Nutrients, factor: number): Nutrients {
  return Object.fromEntries(
    Object.entries(nutrients)
      .filter(([, value]) => value !== undefined)
      .map(([key, value]) => [key, value * factor]),
  ) as Nutrients;
}

const portionFactor = (item: Pick<FoodItem, "unit" | "amount">) =>
  item.unit === "g" ? item.amount / 100 : item.amount;

/** Nutrition for the portion eaten. Not rounded: round only when showing it. */
export function itemNutrients(item: FoodItem): Nutrients {
  return { ...scale(item.basis, portionFactor(item)), ...item.overrides };
}

/** Changes the portion and recalculates from the basis, dropping typed-over numbers. */
export function withAmount(item: FoodItem, amount: number): { item: FoodItem; clearedOverrides: boolean } {
  const { overrides, ...rest } = item;
  return {
    item: { ...rest, amount },
    clearedOverrides: overrides !== undefined && Object.keys(overrides).length > 0,
  };
}

/**
 * Applies numbers the user typed for the current portion. For a manual food they
 * become the food's own values; for a sourced food they are kept as overrides so
 * the original remains available.
 */
export function withTypedNutrients(item: FoodItem, typed: Nutrients): FoodItem {
  if (item.source !== "manual") return { ...item, overrides: { ...item.overrides, ...typed } };
  return { ...item, basis: scale(typed, 1 / portionFactor(item)) };
}

export function manualItem(
  fields: Pick<FoodItem, "id" | "name" | "unit" | "amount">,
  typed: Nutrients,
): FoodItem {
  return withTypedNutrients({ ...fields, basis: { kcal: 0 }, source: "manual" }, typed);
}

export interface Totals {
  kcal: number;
  proteinG: number;
  carbsG: number;
  fatG: number;
  /** How many foods had no value for at least one macro. */
  foodsMissingMacros: number;
}

export function totalOf(items: FoodItem[]): Totals {
  const total: Totals = { kcal: 0, proteinG: 0, carbsG: 0, fatG: 0, foodsMissingMacros: 0 };
  for (const item of items) {
    const nutrients = itemNutrients(item);
    total.kcal += nutrients.kcal;
    for (const macro of MACROS) total[macro] += nutrients[macro] ?? 0;
    if (MACROS.some((macro) => nutrients[macro] === undefined)) total.foodsMissingMacros += 1;
  }
  return total;
}

export const totalOfMeals = (meals: Meal[]) => totalOf(meals.flatMap((meal) => meal.items));

/** The targets in force on a day. Days before the first target use the first one. */
export function targetsFor(all: Targets[], localDate: string): Targets | undefined {
  const sorted = [...all].sort((a, b) => a.effectiveFrom.localeCompare(b.effectiveFrom));
  return sorted.findLast((t) => t.effectiveFrom <= localDate) ?? sorted[0];
}

export const kcalFromMacros = (n: { proteinG: number; carbsG: number; fatG: number }) =>
  n.proteinG * 4 + n.carbsG * 4 + n.fatG * 9;

export type NutritionWarning = "macros_exceed_weight" | "kcal_mismatch" | "very_large";

/** Finds numbers worth a second look. These never block saving or change a value. */
export function checkNutrients(n: Nutrients, grams?: number): NutritionWarning | null {
  const { proteinG, carbsG, fatG } = n;
  const known = (proteinG ?? 0) + (carbsG ?? 0) + (fatG ?? 0);
  if (grams !== undefined && known > grams * 1.05) return "macros_exceed_weight";
  if (n.kcal > 2000) return "very_large";
  if (proteinG === undefined || carbsG === undefined || fatG === undefined) return null;
  const difference = Math.abs(n.kcal - kcalFromMacros({ proteinG, carbsG, fatG }));
  return difference > 20 && difference > n.kcal * 0.25 ? "kcal_mismatch" : null;
}

export function mealName(items: Pick<FoodItem, "name">[]): string {
  const names = items.map((item) => item.name.trim());
  return names.length <= 2 ? names.join(" and ") : `${names[0]}, ${names[1]} and ${names.length - 2} more`;
}
