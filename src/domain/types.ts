import { z } from "zod";

export const SLOTS = ["breakfast", "lunch", "dinner", "snack"] as const;
export type Slot = (typeof SLOTS)[number];

export const localDateSchema = z.iso.date();

/** A missing macro means "not known". It is never treated as a real zero. */
export const nutrientsSchema = z.object({
  kcal: z.number().min(0),
  proteinG: z.number().min(0).optional(),
  carbsG: z.number().min(0).optional(),
  fatG: z.number().min(0).optional(),
  fiberG: z.number().min(0).optional(),
  sugarG: z.number().min(0).optional(),
  sodiumMg: z.number().min(0).optional(),
});
export type Nutrients = z.infer<typeof nutrientsSchema>;

export const foodItemSchema = z.object({
  id: z.string().min(1),
  name: z.string().trim().min(1).max(80),
  unit: z.enum(["g", "serving"]),
  amount: z.number().positive(),
  /** Set when "g" amounts are really milliliters, because the database lists this drink per 100 ml. */
  measure: z.literal("ml").optional(),
  /** Nutrition per 100 g when unit is "g", or per 1 serving. */
  basis: nutrientsSchema,
  /** Numbers the user typed over a sourced value, for this portion only. */
  overrides: nutrientsSchema.partial().optional(),
  source: z.enum(["ai_photo", "ai_text", "usda", "open_food_facts", "manual", "demo"]),
  sourceId: z.string().optional(),
  confidence: z.enum(["low", "medium", "high"]).optional(),
  /** What the AI first said, kept so later estimates can learn from corrections. */
  estimate: z.object({ name: z.string(), amount: z.number().positive() }).optional(),
});
export type FoodItem = z.infer<typeof foodItemSchema>;

export const mealSchema = z.object({
  id: z.string().min(1),
  /** The calendar day where the user was when they logged it. */
  localDate: localDateSchema,
  loggedAt: z.iso.datetime(),
  slot: z.enum(SLOTS),
  name: z.string().min(1),
  items: z.array(foodItemSchema).min(1),
  photoId: z.string().optional(),
  note: z.string().optional(),
  createdAt: z.iso.datetime(),
  updatedAt: z.iso.datetime(),
});
export type Meal = z.infer<typeof mealSchema>;

export const profileSchema = z.object({
  birthDate: localDateSchema,
  formulaSex: z.enum(["male", "female"]),
  heightCm: z.number().min(100).max(250),
  activity: z.enum(["sedentary", "light", "moderate", "very", "extra"]),
  goal: z.enum(["lose", "maintain", "gain"]),
  rateKgPerWeek: z.number().min(0).max(1),
  proteinPerKg: z.number().min(1.2).max(2.2),
  units: z.enum(["metric", "imperial"]),
});
export type Profile = z.infer<typeof profileSchema>;
export type Units = Profile["units"];

export const targetsSchema = z.object({
  effectiveFrom: localDateSchema,
  kcal: z.number().min(800).max(10_000),
  proteinG: z.number().min(0).max(1000),
  carbsG: z.number().min(0).max(2000),
  fatG: z.number().min(0).max(1000),
  isCustom: z.boolean(),
});
export type Targets = z.infer<typeof targetsSchema>;
export type TargetValues = Pick<Targets, "kcal" | "proteinG" | "carbsG" | "fatG">;

export const weightSchema = z.object({
  id: z.string().min(1),
  localDate: localDateSchema,
  kg: z.number().min(30).max(350),
});
export type WeightEntry = z.infer<typeof weightSchema>;

export const waterSchema = z.object({
  id: z.string().min(1),
  localDate: localDateSchema,
  ml: z.number().min(1).max(5000),
});
export type WaterEntry = z.infer<typeof waterSchema>;

/** A favorite the user named, ready to log again. */
export const savedMealSchema = z.object({
  id: z.string().min(1),
  name: z.string().trim().min(1).max(80),
  items: z.array(foodItemSchema).min(1),
  createdAt: z.iso.datetime(),
});
export type SavedMeal = z.infer<typeof savedMealSchema>;
