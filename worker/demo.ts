import type { Estimate } from "../shared/estimate";

/** Fixed sample data so everything works without an AI key. It ignores what was sent. */
export const DEMO_ESTIMATE: Estimate = {
  isFood: true,
  items: [
    {
      name: "Fried eggs", gramsLow: 90, grams: 100, gramsHigh: 115, confidence: "high",
      per100g: { kcal: 196, proteinG: 13.6, carbsG: 0.8, fatG: 14.8 }, assumptions: ["2 large eggs"],
    },
    {
      name: "Toast", gramsLow: 50, grams: 60, gramsHigh: 80, confidence: "medium",
      per100g: { kcal: 290, proteinG: 9, carbsG: 54, fatG: 4 }, assumptions: ["2 slices of white bread"],
    },
    {
      name: "Butter", gramsLow: 5, grams: 10, gramsHigh: 20, confidence: "low",
      per100g: { kcal: 717, proteinG: 0.9, carbsG: 0.1, fatG: 81 }, assumptions: ["Spread thinly on both slices"],
    },
  ],
  questions: [
    {
      question: "How were the eggs cooked?",
      options: [
        { label: "No added oil", changes: [], adds: [] },
        { label: "1 teaspoon oil", changes: [], adds: [{ name: "Cooking oil", grams: 4.5, per100g: { kcal: 884, proteinG: 0, carbsG: 0, fatG: 100 } }] },
        { label: "1 tablespoon oil", changes: [], adds: [{ name: "Cooking oil", grams: 13.5, per100g: { kcal: 884, proteinG: 0, carbsG: 0, fatG: 100 } }] },
      ],
    },
    {
      question: "How thick was the toast?",
      options: [
        { label: "Regular", changes: [], adds: [] },
        { label: "Thick cut", changes: [{ item: 1, multiplier: 1.5 }], adds: [] },
      ],
    },
  ],
};
