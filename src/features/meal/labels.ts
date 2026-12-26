import type { FoodItem, Slot } from "../../domain/types";

export const SLOT_LABEL: Record<Slot, string> = {
  breakfast: "Breakfast",
  lunch: "Lunch",
  dinner: "Dinner",
  snack: "Snack",
};

export const SOURCE_LABEL: Record<FoodItem["source"], string> = {
  ai_photo: "AI estimate",
  ai_text: "AI estimate",
  usda: "USDA database",
  open_food_facts: "Open Food Facts",
  manual: "Typed by you",
  demo: "Demo data",
};
