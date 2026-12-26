import type { BarcodeResponse } from "../../../shared/foods";
import { foodItemFrom } from "../../domain/foodItem";
import { newId } from "../../domain/id";
import { itemNutrients, MACROS, manualItem, withAmount, withTypedNutrients } from "../../domain/nutrition";
import type { Estimate, Question } from "../../../shared/estimate";
import type { FoodItem, Nutrients } from "../../domain/types";
import { parseNumber, toInput } from "../../domain/units";

export const NUTRIENT_FIELDS = ["kcal", ...MACROS] as const;
type NutrientField = (typeof NUTRIENT_FIELDS)[number];
type TextField = "name" | "amount" | NutrientField;

/** One food while it is being edited. Text is kept as typed. */
export interface FoodForm extends Record<TextField, string> {
  id: string;
  unit: FoodItem["unit"];
  /**
   * The saved food this came from. While present, changing the amount rescales the
   * numbers. A new food has none, so its numbers simply describe the amount given.
   */
  saved?: FoodItem | undefined;
  /** Typed-over numbers were replaced because the amount changed. */
  overridesCleared?: boolean;
  /** The amount that the "1" portion button stands for. */
  portion?: number | undefined;
  /** The plausible weight in grams. Gone once the user gives an exact amount. */
  range?: { low: number; high: number } | undefined;
  assumptions?: string[];
  /** Position in the AI's list, which question answers refer to. */
  index?: number;
  /** Usual portions of a database food, such as "1 cup". Present only for foods picked from a database. */
  servings?: { label: string; grams: number }[];
  note?: string;
  /** The question whose answer added this food. */
  addedBy?: number;
}

export const emptyForm = (): FoodForm => ({
  id: newId(), name: "", unit: "serving", amount: "1", kcal: "", proteinG: "", carbsG: "", fatG: "",
});

const nutrientTexts = (item: FoodItem): Record<NutrientField, string> => {
  const n = itemNutrients(item);
  return { kcal: toInput(n.kcal), proteinG: toInput(n.proteinG), carbsG: toInput(n.carbsG), fatG: toInput(n.fatG) };
};

// Servings can be small fractions, so they keep more precision.
const amountText = (item: FoodItem) =>
  item.unit === "g" ? toInput(item.amount) : String(Math.round(item.amount * 1000) / 1000);

export const formFrom = (item: FoodItem): FoodForm => ({
  id: item.id,
  name: item.name,
  unit: item.unit,
  amount: amountText(item),
  ...nutrientTexts(item),
  saved: item,
  portion: item.amount,
});

export const isBlank = (form: FoodForm) => !form.saved && NUTRIENT_FIELDS.every((field) => !form[field]) && !form.name;

/** A food picked from a database, starting at its usual serving. */
export function formFromDatabase({ food, hasCalories }: BarcodeResponse): FoodForm {
  if (hasCalories) return { ...formFrom(foodItemFrom(food, food.servings[0]?.grams ?? 100)), servings: food.servings };
  const { proteinG, carbsG, fatG } = food.per100g;
  return {
    ...emptyForm(),
    name: food.name,
    unit: "g",
    amount: "100",
    proteinG: toInput(proteinG),
    carbsG: toInput(carbsG),
    fatG: toInput(fatG),
    note: `The database has no calories for this product. Type them from the label, for 100 ${food.measure}.`,
  };
}

function resize(form: FoodForm, amount: number): FoodForm {
  if (!form.saved || amount <= 0) return form;
  const { item, clearedOverrides } = withAmount(form.saved, amount);
  const factor = amount / form.saved.amount;
  return {
    ...form,
    ...nutrientTexts(item),
    amount: amountText(item),
    saved: item,
    range: form.range && { low: form.range.low * factor, high: form.range.high * factor },
    overridesCleared: clearedOverrides || (form.overridesCleared ?? false),
  };
}

export const PORTIONS = [0.5, 1, 1.5, 2] as const;
export const choosePortion = (form: FoodForm, share: number) => resize(form, (form.portion ?? 1) * share);
export const portionOf = (form: FoodForm) =>
  PORTIONS.find((share) => form.saved && form.portion && Math.abs(form.saved.amount / form.portion - share) < 0.001);

/** Changes what "1 portion" means, keeping the chosen share of it. */
const multiply = (form: FoodForm, factor: number): FoodForm =>
  form.saved ? { ...resize(form, form.saved.amount * factor), portion: (form.portion ?? form.saved.amount) * factor } : form;

type AiSource = "ai_photo" | "ai_text" | "demo";

export function formsFromEstimate(estimate: Estimate, source: AiSource): FoodForm[] {
  return estimate.items.map((item, index) => ({
    ...formFrom({
      id: newId(),
      name: item.name,
      unit: "g",
      amount: item.grams,
      basis: item.per100g,
      source,
      confidence: item.confidence,
      estimate: { name: item.name, amount: item.grams },
    }),
    range: { low: item.gramsLow, high: item.gramsHigh },
    assumptions: item.assumptions,
    index,
  }));
}

/** Swaps one answer for another, undoing the old effect first. No AI call needed. */
export function changeAnswer(
  foods: FoodForm[],
  question: Question,
  position: number,
  from: number,
  to: number,
  source: AiSource,
): FoodForm[] {
  const before = question.options[from];
  const after = question.options[to];
  if (!before || !after || from === to) return foods;
  const factorFor = (index: number | undefined) => {
    const product = (option: typeof before) =>
      option.changes.filter((c) => c.item === index).reduce((total, c) => total * c.multiplier, 1);
    return product(after) / product(before);
  };
  const kept = foods.filter((food) => food.addedBy !== position);
  return [
    ...kept.map((food) => {
      const factor = food.index === undefined ? 1 : factorFor(food.index);
      return factor === 1 ? food : multiply(food, factor);
    }),
    ...after.adds.map((food) => ({
      ...formFrom({ id: newId(), name: food.name, unit: "g" as const, amount: food.grams, basis: food.per100g, source }),
      assumptions: [`Added because you answered "${after.label}"`],
      addedBy: position,
    })),
  ];
}

/** The plausible calories for the whole meal, or undefined when nothing is uncertain. */
export function kcalRange(foods: FoodForm[]): { low: number; high: number } | undefined {
  let low = 0;
  let high = 0;
  for (const { saved, range, kcal } of foods) {
    const likely = saved ? itemNutrients(saved).kcal : (parseNumber(kcal) ?? 0);
    low += saved && range ? likely * (range.low / saved.amount) : likely;
    high += saved && range ? likely * (range.high / saved.amount) : likely;
  }
  return high - low > high * 0.05 ? { low, high } : undefined;
}

/** Reads the four numbers. Blank macros are left out because they are unknown, not zero. */
export function typedNutrients(form: FoodForm): Nutrients | undefined {
  const kcal = parseNumber(form.kcal);
  if (kcal === undefined) return undefined;
  const typed: Nutrients = { kcal };
  for (const macro of MACROS) {
    const value = parseNumber(form[macro]);
    if (value !== undefined) typed[macro] = value;
  }
  return typed;
}

export function changeText(form: FoodForm, field: TextField, value: string): FoodForm {
  const next = { ...form, [field]: value };
  if (!form.saved || field === "name") return next;

  if (field === "amount") {
    const amount = parseNumber(value);
    if (!amount) return next;
    return { ...resize(form, amount), amount: value, portion: amount, range: undefined };
  }
  const typed = typedNutrients(next);
  return typed ? { ...next, saved: withTypedNutrients(form.saved, typed), overridesCleared: false, range: undefined } : next;
}

/** Grams and servings can't be converted, so the numbers now describe the new amount. */
export function changeUnit(form: FoodForm, unit: FoodItem["unit"]): FoodForm {
  if (unit === form.unit) return form;
  return { ...form, unit, amount: unit === "g" ? "" : "1", saved: undefined, portion: undefined, range: undefined, overridesCleared: false };
}

export type FormErrors = Partial<Record<TextField, string>>;

const MAX_AMOUNT = { g: 5000, serving: 100 };

export function validate(form: FoodForm): FormErrors {
  const errors: FormErrors = {};
  const name = form.name.trim();
  if (!name) errors.name = "Enter a name";
  else if (name.length > 80) errors.name = "Use 80 characters or fewer";

  const amount = parseNumber(form.amount);
  if (!amount) errors.amount = "Enter an amount above 0";
  else if (amount > MAX_AMOUNT[form.unit]) errors.amount = `Enter ${MAX_AMOUNT[form.unit]} or less`;

  const kcal = parseNumber(form.kcal);
  if (kcal === undefined) errors.kcal = "Enter the calories";
  else if (kcal > 10_000) errors.kcal = "Enter 10000 or less";

  for (const macro of MACROS) {
    if (form[macro].trim() === "") continue;
    const value = parseNumber(form[macro]);
    if (value === undefined) errors[macro] = "Use a number";
    else if (value > 2000) errors[macro] = "Too high";
  }
  return errors;
}

/** Call only when validate() found nothing. */
export function toItem(form: FoodForm): FoodItem {
  const name = form.name.trim();
  // The saved copy holds exact values; the text on screen is rounded.
  if (form.saved) return { ...form.saved, name };
  const typed = typedNutrients(form);
  const amount = parseNumber(form.amount);
  if (!typed || !amount) throw new Error("toItem called with an invalid form");
  return manualItem({ id: form.id, name, unit: form.unit, amount }, typed);
}
