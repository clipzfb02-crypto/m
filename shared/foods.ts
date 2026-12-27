import { z } from "zod";
import { nutrientsSchema } from "../src/domain/types";

/** One food from a public database. Names are other people's text: show them only as text. */
export const foodResultSchema = z.object({
  source: z.enum(["usda", "open_food_facts"]),
  sourceId: z.string().min(1),
  name: z.string().min(1).max(80),
  brand: z.string().min(1).max(80).optional(),
  /**
   * Some drinks are listed per 100 ml. Then `per100g` and `grams` count milliliters,
   * which gives the right numbers as long as the amount is typed in ml too.
   */
  measure: z.enum(["g", "ml"]),
  servings: z.array(z.object({ label: z.string().min(1).max(60), grams: z.number().positive().max(5000) })).max(8),
  per100g: nutrientsSchema,
});
export type FoodResult = z.infer<typeof foodResultSchema>;

/** A product found without calories. Whatever else is known can fill in the manual form. */
export const incompleteFoodSchema = foodResultSchema.extend({ per100g: nutrientsSchema.partial() });
export type IncompleteFood = z.infer<typeof incompleteFoodSchema>;

export const MIN_QUERY = 2;
export const MAX_QUERY = 100;

export const foodSearchResponseSchema = z.object({ foods: z.array(foodResultSchema) });
export type FoodSearchResponse = z.infer<typeof foodSearchResponseSchema>;

export const barcodeResponseSchema = z.discriminatedUnion("hasCalories", [
  z.object({ hasCalories: z.literal(true), food: foodResultSchema }),
  z.object({ hasCalories: z.literal(false), food: incompleteFoodSchema }),
]);
export type BarcodeResponse = z.infer<typeof barcodeResponseSchema>;
