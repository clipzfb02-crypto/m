import { z } from "zod";

/** The one contract between the AI, our server and the browser. */
const per100gSchema = z.object({
  kcal: z.number().min(0).max(900),
  proteinG: z.number().min(0).max(100),
  carbsG: z.number().min(0).max(100),
  fatG: z.number().min(0).max(100),
});
const grams = z.number().min(0.1).max(3000);
const name = z.string().min(1).max(80);

export const estimateSchema = z.object({
  isFood: z.boolean(),
  items: z
    .array(
      z.object({
        name,
        gramsLow: grams,
        grams,
        gramsHigh: grams,
        per100g: per100gSchema,
        confidence: z.enum(["low", "medium", "high"]),
        assumptions: z.array(z.string().max(200)).max(4),
      }),
    )
    .max(15),
  questions: z
    .array(
      z.object({
        question: z.string().min(1).max(160),
        options: z
          .array(
            z.object({
              label: z.string().min(1).max(40),
              changes: z.array(z.object({ item: z.number().int().min(0).max(14), multiplier: z.number().min(0.1).max(5) })).max(15),
              adds: z.array(z.object({ name, grams, per100g: per100gSchema })).max(3),
            }),
          )
          .min(2)
          .max(4),
      }),
    )
    .max(2),
});
export type Estimate = z.infer<typeof estimateSchema>;
export type EstimatedFood = Estimate["items"][number];
export type Question = Estimate["questions"][number];
export type Per100g = z.infer<typeof per100gSchema>;

export const MAX_TEXT = 500;
/** Characters of JSON. A prepared photo is normally well under a quarter of this. */
export const MAX_BODY = 2_000_000;

export const correctionSchema = z.object({ name, estimatedGrams: grams, actualGrams: grams });
export type Correction = z.infer<typeof correctionSchema>;

export const analyzeRequestSchema = z
  .object({
    /** Base64 JPEG. Every JPEG starts with these characters. */
    photo: z.string().startsWith("/9j/").optional(),
    text: z.string().trim().max(MAX_TEXT).optional(),
    corrections: z.array(correctionSchema).max(10).default([]),
  })
  .refine((input) => input.photo || input.text, "Send a photo or a description");
export type AnalyzeRequest = z.infer<typeof analyzeRequestSchema>;

export const statusSchema = z.object({
  provider: z.enum(["demo", "gemini"]),
  providerName: z.string(),
  needsCode: z.boolean(),
});
export type AiStatus = z.infer<typeof statusSchema>;

export const ERROR_CODES = [
  "BAD_REQUEST", "TOO_LARGE", "NOT_FOUND", "FORBIDDEN", "SETUP_REQUIRED", "CODE_REQUIRED", "LOCKED",
  "DAILY_LIMIT", "PROVIDER_BUSY", "TIMEOUT", "BAD_ANSWER", "PROVIDER_ERROR", "OFFLINE",
] as const;
export type ErrorCode = (typeof ERROR_CODES)[number];
export const errorSchema = z.object({
  error: z.object({ code: z.enum(ERROR_CODES), message: z.string(), retryable: z.boolean() }),
});

const energyOf = (n: Per100g) => n.proteinG * 4 + n.carbsG * 4 + n.fatG * 9;

/** Physical checks a schema can't express. Returns a problem, or the tidied estimate. */
export function checkEstimate(estimate: Estimate): { problem: string } | { estimate: Estimate } {
  if (!estimate.isFood) return { estimate: { isFood: false, items: [], questions: [] } };
  if (estimate.items.length === 0) return { problem: "isFood is true but items is empty" };

  const foods = [
    ...estimate.items.map((item) => item),
    ...estimate.questions.flatMap((q) => q.options.flatMap((o) => o.adds)),
  ];
  const impossible = foods.find(({ per100g: n }) => n.proteinG + n.carbsG + n.fatG > 105);
  if (impossible) return { problem: `${impossible.name}: protein, carbs and fat exceed 100 g per 100 g` };

  const items = estimate.items.map((item): EstimatedFood => {
    const [gramsLow = item.grams, likely = item.grams, gramsHigh = item.grams] = [item.gramsLow, item.grams, item.gramsHigh].sort((a, b) => a - b);
    const gap = Math.abs(item.per100g.kcal - energyOf(item.per100g));
    const doubtful = gap > 20 && gap > item.per100g.kcal * 0.25;
    return { ...item, gramsLow, grams: likely, gramsHigh, confidence: doubtful ? "low" : item.confidence };
  });
  const questions = estimate.questions
    .map((q) => ({
      ...q,
      options: q.options.map((o, index) =>
        // The first answer always means "as estimated", whatever the model attached to it.
        index === 0 ? { ...o, changes: [], adds: [] } : { ...o, changes: o.changes.filter((c) => c.item < items.length) }),
    }))
    // A question whose answers change nothing only wastes the person's time.
    .filter((q) => q.options.some((o) => o.changes.length > 0 || o.adds.length > 0));
  return { estimate: { isFood: true, items, questions } };
}
