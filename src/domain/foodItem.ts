import type { FoodResult } from "../../shared/foods";
import { newId } from "./id";
import type { FoodItem } from "./types";

/** A database food as eaten. For a food listed per 100 ml, pass the amount in ml. */
export function foodItemFrom(food: FoodResult, grams: number): FoodItem {
  return {
    id: newId(),
    name: food.name,
    unit: "g",
    amount: grams,
    ...(food.measure === "ml" && { measure: "ml" as const }),
    basis: food.per100g,
    source: food.source,
    sourceId: food.sourceId,
  };
}
