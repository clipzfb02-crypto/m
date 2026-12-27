import type { FoodItem, Slot } from "../../domain/types";
import { toInput } from "../../domain/units";

export const SLOT_LABEL: Record<Slot, string> = {
  breakfast: "Breakfast",
  lunch: "Lunch",
  dinner: "Dinner",
  snack: "Snack",
};

/** "150 g", "330 ml" or "2 servings". */
export const amountLabel = (item: Pick<FoodItem, "unit" | "measure" | "amount">) =>
  item.unit === "g" ? `${toInput(item.amount)} ${item.measure ?? "g"}` : `${toInput(item.amount)} ${item.amount === 1 ? "serving" : "servings"}`;

export const SOURCE_LABEL: Record<FoodItem["source"], string> = {
  ai_photo: "AI estimate",
  ai_text: "AI estimate",
  usda: "USDA database",
  open_food_facts: "Open Food Facts",
  manual: "Typed by you",
  demo: "Demo data",
};
