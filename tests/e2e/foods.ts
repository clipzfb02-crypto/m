import type { FoodResult } from "../../shared/foods";

/** Made-up values in the shape the server returns. */
export const FOODS: FoodResult[] = [
  {
    source: "usda", sourceId: "1", name: "Greek yogurt, plain", brand: "Test Dairy", measure: "g",
    servings: [{ label: "1 container", grams: 170 }, { label: "1 cup", grams: 240 }],
    per100g: { kcal: 60, proteinG: 10, carbsG: 4, fatG: 0.5 },
  },
  { source: "usda", sourceId: "2", name: "Yogurt drink", measure: "ml", servings: [], per100g: { kcal: 70 } },
];
