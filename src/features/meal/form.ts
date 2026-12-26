import { newId } from "../../domain/id";
import { itemNutrients, MACROS, manualItem, withAmount, withTypedNutrients } from "../../domain/nutrition";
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
}

export const emptyForm = (): FoodForm => ({
  id: newId(), name: "", unit: "serving", amount: "1", kcal: "", proteinG: "", carbsG: "", fatG: "",
});

const nutrientTexts = (item: FoodItem): Record<NutrientField, string> => {
  const n = itemNutrients(item);
  return { kcal: toInput(n.kcal), proteinG: toInput(n.proteinG), carbsG: toInput(n.carbsG), fatG: toInput(n.fatG) };
};

export const formFrom = (item: FoodItem): FoodForm => ({
  id: item.id,
  name: item.name,
  unit: item.unit,
  // Amounts can be small fractions, so keep more precision than other fields.
  amount: String(Math.round(item.amount * 1000) / 1000),
  ...nutrientTexts(item),
  saved: item,
});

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
    const { item, clearedOverrides } = withAmount(form.saved, amount);
    return {
      ...next,
      ...nutrientTexts(item),
      saved: item,
      overridesCleared: clearedOverrides || (form.overridesCleared ?? false),
    };
  }
  const typed = typedNutrients(next);
  return typed ? { ...next, saved: withTypedNutrients(form.saved, typed), overridesCleared: false } : next;
}

/** Grams and servings can't be converted, so the numbers now describe the new amount. */
export function changeUnit(form: FoodForm, unit: FoodItem["unit"]): FoodForm {
  if (unit === form.unit) return form;
  return { ...form, unit, amount: unit === "g" ? "" : "1", saved: undefined, overridesCleared: false };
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
