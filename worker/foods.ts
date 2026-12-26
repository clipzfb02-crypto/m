import { z } from "zod";
import { MAX_QUERY, MIN_QUERY, type BarcodeResponse, type FoodResult } from "../shared/foods";
import { normalizeBarcode } from "../src/domain/barcode";
import type { Nutrients } from "../src/domain/types";
import { ApiError } from "./errors";

const USDA_SEARCH = "https://api.nal.usda.gov/fdc/v1/foods/search";
const OPEN_FOOD_FACTS = "https://world.openfoodfacts.org/api/v3.6/product";
const USER_AGENT = "CalorieDiary/0.1";
const TIMEOUT_MS = 8_000;
const KJ_PER_KCAL = 4.184;
const MAX_SERVINGS = 8;

type Measure = FoodResult["measure"];

// Outside data: one odd field becomes "not known" instead of losing the whole food.
const text = z.string().optional().catch(undefined);
const number = z.union([z.number(), z.string().trim().min(1).transform(Number)]).pipe(z.number()).optional().catch(undefined);

/** Makes database text safe to show in one line: no control or direction-changing characters. */
function clean(value: string | undefined, max: number): string | undefined {
  const tidy = value?.replace(/[\p{Cc}\p{Cf}\s]+/gu, " ").trim();
  return tidy ? Array.from(tidy).slice(0, max).join("").trim() : undefined;
}

/** Keeps a value only if it is physically possible, because both databases contain typing mistakes. */
const within = (value: number | undefined, max: number) =>
  value !== undefined && value >= 0 && value <= max ? value : undefined;

interface RawNutrients extends Partial<Nutrients> {
  kj?: number | undefined;
}

function plausible(raw: RawNutrients, measure: Measure): Partial<Nutrients> {
  // 100 ml of syrup weighs well over 100 g.
  const maxGrams = measure === "ml" ? 150 : 100;
  const checked = {
    kcal: within(raw.kcal, 910) ?? within(raw.kj === undefined ? undefined : raw.kj / KJ_PER_KCAL, 910),
    proteinG: within(raw.proteinG, maxGrams),
    carbsG: within(raw.carbsG, maxGrams),
    fatG: within(raw.fatG, maxGrams),
    fiberG: within(raw.fiberG, maxGrams),
    sugarG: within(raw.sugarG, maxGrams),
    sodiumMg: within(raw.sodiumMg, 40_000),
  };
  return Object.fromEntries(Object.entries(checked).filter(([, value]) => value !== undefined));
}

function readMeasure(unit: string | undefined): Measure | undefined {
  const name = unit?.toLowerCase();
  if (name === "g" || name === "grm") return "g";
  if (name === "ml" || name === "mlt") return "ml";
  return undefined;
}

function serving(label: string | undefined, grams: number | undefined): FoodResult["servings"] {
  if (!grams || grams < 0 || grams > 5000) return [];
  return [{ label: clean(label, 60) ?? "1 serving", grams: Math.round(grams * 10) / 10 || grams }];
}

async function getJson(fetcher: typeof fetch, url: string, init: RequestInit, failureFor: (status: number) => ApiError): Promise<unknown> {
  const signal = AbortSignal.timeout(TIMEOUT_MS);
  try {
    const response = await fetcher(url, { ...init, signal, headers: { ...init.headers, Accept: "application/json", "User-Agent": USER_AGENT } });
    if (!response.ok) throw failureFor(response.status);
    return await response.json();
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (signal.aborted) throw new ApiError("TIMEOUT", 504, "The food database took too long. Try again.", true);
    throw failureFor(500);
  }
}

// The live search and the published specification name these fields differently, so accept both.
const usdaNutrientSchema = z
  .object({ nutrientNumber: number, number, value: number, amount: number })
  .transform((n) => ({ number: n.nutrientNumber ?? n.number, value: n.value ?? n.amount }));
const usdaFoodSchema = z.object({
  fdcId: z.number(),
  description: z.string(),
  dataType: text,
  brandName: text,
  brandOwner: text,
  servingSize: number,
  servingSizeUnit: text,
  householdServingFullText: text,
  foodNutrients: z.array(usdaNutrientSchema).catch([]),
  foodMeasures: z.array(z.object({ disseminationText: text, gramWeight: number })).catch([]),
});
/** "1 ONZ" on the label data means one ounce. */
const usdaServingLabel = (label: string | undefined) => label?.toLowerCase().replace(/\bonz\b/, "oz");

const usdaResponseSchema = z.object({ foods: z.array(z.unknown()) });

/** USDA types many branded names in capitals only. */
const sentenceCase = (name: string) =>
  /\p{Ll}/u.test(name) ? name : name.charAt(0) + name.slice(1).toLowerCase();

function fromUsda(input: unknown): FoodResult[] {
  const parsed = usdaFoodSchema.safeParse(input);
  if (!parsed.success) return [];
  const food = parsed.data;
  const name = clean(sentenceCase(food.description.trim()), 80);
  // Branded nutrition is per 100 g, or per 100 ml when the serving is measured in ml.
  const servingMeasure = readMeasure(food.servingSizeUnit);
  const measure = food.dataType === "Branded" ? (servingMeasure ?? "g") : "g";
  const nutrient = (id: number) => food.foodNutrients.find((n) => n.number === id)?.value;
  const { kcal, ...others } = plausible(
    {
      // Foundation foods often have calories only under the two "Atwater" numbers.
      kcal: nutrient(208) ?? nutrient(958) ?? nutrient(957),
      kj: nutrient(268),
      proteinG: nutrient(203),
      fatG: nutrient(204),
      carbsG: nutrient(205),
      fiberG: nutrient(291),
      sugarG: nutrient(269),
      sodiumMg: nutrient(307),
    },
    measure,
  );
  if (!name || kcal === undefined) return [];

  const brand = clean(food.brandName, 80) ?? clean(food.brandOwner, 80);
  const servings = [
    ...(servingMeasure ? serving(usdaServingLabel(food.householdServingFullText), food.servingSize) : []),
    ...food.foodMeasures
      .filter((m) => m.disseminationText && m.disseminationText !== "Quantity not specified")
      .flatMap((m) => serving(m.disseminationText, m.gramWeight)),
  ].slice(0, MAX_SERVINGS);
  return [{ source: "usda", sourceId: String(food.fdcId), name, ...(brand && { brand }), measure, servings, per100g: { kcal, ...others } }];
}

function usdaFailure(status: number): ApiError {
  if (status === 429) return new ApiError("PROVIDER_BUSY", 503, "The food database is busy. Try again later, or type the numbers.", true);
  if (status === 401 || status === 403) return new ApiError("SETUP_REQUIRED", 503, "The food database rejected the server's key. Check it in the server settings.");
  return new ApiError("PROVIDER_ERROR", 502, "The food database had a problem. Try again.", true);
}

export async function searchFoods(query: string, apiKey: string | undefined, fetcher: typeof fetch): Promise<FoodResult[]> {
  // Quotes, plus, minus and similar signs are search commands at USDA, not part of a food's name.
  const words = query.toLowerCase().replace(/[^\p{L}\p{M}\p{N}%'.,\s-]/gu, " ").replace(/(^|\s)-+/g, " ").replace(/\s+/g, " ").trim();
  if (words.length < MIN_QUERY || query.length > MAX_QUERY) throw new ApiError("BAD_REQUEST", 400, "Type a food name to search.");
  if (!apiKey) throw new ApiError("SETUP_REQUIRED", 503, "Food search isn't set up yet. The server needs a USDA key.");

  const body = await getJson(
    fetcher,
    `${USDA_SEARCH}?api_key=${encodeURIComponent(apiKey)}`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query: words, pageSize: 25, dataType: ["Foundation", "SR Legacy", "Survey (FNDDS)", "Branded"] }),
    },
    usdaFailure,
  );
  const parsed = usdaResponseSchema.safeParse(body);
  if (!parsed.success) throw usdaFailure(500);
  // Rows that would look the same on screen don't help anyone choose.
  const seen = new Set<string>();
  return parsed.data.foods.flatMap(fromUsda).filter((food) => {
    const look = JSON.stringify([food.name, food.brand, Math.round(food.per100g.kcal)]).toLowerCase();
    return !seen.has(look) && seen.add(look);
  });
}

const offNutrientSchema = z.object({ value: number, unit: text, source: text }).optional().catch(undefined);
const offResponseSchema = z.object({
  product: z.object({
    code: text,
    product_name: text,
    product_name_en: text,
    generic_name: text,
    brands: text,
    serving_size: text,
    serving_quantity: number,
    serving_quantity_unit: text,
    nutrition: z
      .object({
        aggregated_set: z.object({ per: text, preparation: text, nutrients: z.record(z.string(), offNutrientSchema).catch({}) }),
      })
      .optional()
      .catch(undefined),
  }),
});

function offFailure(status: number): ApiError {
  if (status === 404) return new ApiError("NOT_FOUND", 404, "This product isn't in Open Food Facts yet. You can type the numbers from the label.");
  if (status === 429) return new ApiError("PROVIDER_BUSY", 503, "Open Food Facts is busy. Try again in a minute, or type the numbers.", true);
  return new ApiError("PROVIDER_ERROR", 502, "Open Food Facts had a problem. Try again, or type the numbers.", true);
}

export async function lookUpBarcode(code: string, fetcher: typeof fetch): Promise<BarcodeResponse> {
  const barcode = normalizeBarcode(code);
  if (!barcode) throw new ApiError("BAD_REQUEST", 400, "That barcode number isn't right. Check the digits.");

  const fields = Object.keys(offResponseSchema.shape.product.shape).join(",");
  const body = await getJson(fetcher, `${OPEN_FOOD_FACTS}/${barcode}.json?fields=${fields}`, {}, offFailure);
  const parsed = offResponseSchema.safeParse(body);
  if (!parsed.success) throw offFailure(500);
  const { product } = parsed.data;

  const set = product.nutrition?.aggregated_set;
  const measure: Measure = set?.per === "100ml" ? "ml" : "g";
  const nutrient = (name: string, unit = "g") => {
    const found = set?.per === "100g" || set?.per === "100ml" ? set.nutrients[name] : undefined;
    // Many values are guessed from the ingredient list. Those aren't what the label says.
    return found?.unit === unit && found.source !== "estimate" ? found.value : undefined;
  };
  const sodiumG = nutrient("sodium");
  const { kcal, ...others } = plausible(
    {
      kcal: nutrient("energy-kcal", "kcal"),
      kj: nutrient("energy-kj", "kJ"),
      proteinG: nutrient("proteins"),
      carbsG: nutrient("carbohydrates"),
      fatG: nutrient("fat"),
      fiberG: nutrient("fiber"),
      sugarG: nutrient("sugars"),
      sodiumMg: sodiumG === undefined ? undefined : sodiumG * 1000,
    },
    measure,
  );

  const brand = clean(product.brands?.split(",")[0], 80);
  const prepared = set?.preparation === "prepared" ? " (prepared)" : "";
  const name = clean(product.product_name, 60) ?? clean(product.product_name_en, 60) ?? clean(product.generic_name, 60) ?? brand?.slice(0, 60) ?? `Product ${barcode}`;
  const food = {
    source: "open_food_facts" as const,
    sourceId: clean(product.code, 20) ?? barcode,
    name: name + prepared,
    ...(brand && { brand }),
    measure,
    servings: readMeasure(product.serving_quantity_unit) ? serving(product.serving_size, product.serving_quantity) : [],
  };
  return kcal === undefined
    ? { hasCalories: false, food: { ...food, per100g: others } }
    : { hasCalories: true, food: { ...food, per100g: { kcal, ...others } } };
}
