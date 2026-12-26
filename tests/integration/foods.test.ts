import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { barcodeResponseSchema, foodSearchResponseSchema } from "../../shared/foods";
import type { ApiError } from "../../worker/errors";
import { lookUpBarcode, searchFoods } from "../../worker/foods";

let fetcher: ReturnType<typeof vi.fn<typeof fetch>>;
beforeEach(() => { fetcher = vi.fn<typeof fetch>(); });
afterEach(() => vi.useRealTimers());

const answerWith = (body: unknown, status = 200) => fetcher.mockImplementation(async () => Response.json(body, { status }));
const failure = async (work: Promise<unknown>) => (await work.then(() => { throw new Error("expected a failure"); }, (e: unknown) => e)) as ApiError;
const callHeaders = () => new Headers(fetcher.mock.calls[0]?.[1]?.headers);

// Real Open Food Facts v3.6 answers from December 26, 2026, with unused fields removed.
const NUTELLA = {
  code: "3017624010701", errors: [], status: "success",
  product: {
    code: "3017624010701", brands: "Ferrero", product_name: "Nutella", generic_name: "",
    nutrition: { aggregated_set: { per: "100g", preparation: "as_sold", nutrients: {
      "energy-kcal": { source: "packaging", unit: "kcal", value: 539, value_computed: 533.3 },
      "energy-kj": { source: "packaging", unit: "kJ", value: 2228, value_computed: 2227.9 },
      carbohydrates: { source: "packaging", unit: "g", value: 57.5 },
      fat: { source: "packaging", unit: "g", value: 30.9 },
      proteins: { source: "packaging", unit: "g", value: 6.3 },
      sodium: { source: "packaging", unit: "g", value: 0.043, value_computed: 0.043 },
      sugars: { source: "packaging", unit: "g", value: 56.3 },
    } } },
  },
};
const COLA = {
  code: "0049000028904", errors: [], status: "success_with_warnings",
  product: {
    code: "0049000028904", brands: "Coca-Cola", product_name: "Coca-Cola Original Taste Soda",
    serving_quantity: 355, serving_quantity_unit: "ml", serving_size: "355ml",
    nutrition: { aggregated_set: { per: "100ml", preparation: "as_sold", nutrients: {
      "added-sugars": { modifier: "~", source: "estimate", unit: "g", value: 24.71 },
      "energy-kcal": { source: "packaging", unit: "kcal", value: 39.4366197183099, value_computed: 156 },
      "energy-kj": { modifier: "~", source: "packaging", unit: "kJ", value: 186.760563380282 },
      carbohydrates: { source: "packaging", unit: "g", value: 10.9859154929577 },
      fat: { source: "packaging", unit: "g", value: 0 },
      proteins: { source: "packaging", unit: "g", value: 0 },
    } } },
  },
};
const NOT_FOUND = { code: "00000017", errors: [{ message: { id: "product_not_found" } }], result: { id: "product_not_found" }, status: "failure" };

type OffNutrients = Record<string, { unit: string; value?: number; source: string }>;
const offProduct = (nutrients: OffNutrients, product: object = {}, set: object = {}) =>
  ({ product: { ...NUTELLA.product, nutrition: { aggregated_set: { per: "100g", preparation: "as_sold", ...set, nutrients } }, ...product } });

describe("lookUpBarcode", () => {
  it("reads a product and identifies the app without personal details", async () => {
    answerWith(NUTELLA);
    const result = await lookUpBarcode("3017624010701", fetcher);
    expect(result).toEqual({
      hasCalories: true,
      food: {
        source: "open_food_facts", sourceId: "3017624010701", name: "Nutella", brand: "Ferrero", measure: "g", servings: [],
        per100g: { kcal: 539, proteinG: 6.3, carbsG: 57.5, fatG: 30.9, sugarG: 56.3, sodiumMg: 43 },
      },
    });
    expect(barcodeResponseSchema.parse(result)).toEqual(result);
    expect(String(fetcher.mock.calls[0]?.[0])).toMatch(/^https:\/\/world\.openfoodfacts\.org\/api\/v3\.6\/product\/3017624010701\.json\?fields=code,product_name,.*nutrition$/);
    expect(callHeaders().get("User-Agent")).toBe("CalorieDiary/0.1");
  });

  it("keeps drinks in milliliters and ignores nutrition guessed from ingredients", async () => {
    answerWith(COLA);
    const { food } = await lookUpBarcode("049000028904", fetcher);
    expect(String(fetcher.mock.calls[0]?.[0])).toContain("/0049000028904.json");
    expect(food).toMatchObject({ measure: "ml", servings: [{ label: "355ml", grams: 355 }] });
    expect((food.per100g.kcal ?? 0) * 3.55).toBeCloseTo(140);
    expect(food.per100g).not.toHaveProperty("fiberG");
    expect(food.per100g).not.toHaveProperty("sugarG");
  });

  it("converts kilojoules when there are no calories", async () => {
    answerWith(offProduct({ "energy-kj": { unit: "kJ", value: 418.4, source: "packaging" } }));
    const result = await lookUpBarcode("3017624010701", fetcher);
    expect(result.hasCalories).toBe(true);
    expect(result.food.per100g.kcal).toBeCloseTo(100);
  });

  it.each<[string, OffNutrients, object]>([
    ["are missing", {}, {}],
    ["are only an estimate", { "energy-kcal": { unit: "kcal", value: 0, source: "estimate" } }, {}],
    ["are impossible", { "energy-kcal": { unit: "kcal", value: 2228, source: "packaging" } }, {}],
    ["are for an unknown amount", { "energy-kcal": { unit: "kcal", value: 90, source: "packaging" } }, { per: "serving" }],
  ])("says so when calories %s", async (_why, nutrients, set) => {
    answerWith(offProduct({ ...nutrients, proteins: { unit: "g", value: 5, source: "packaging" } }, {}, set));
    const result = await lookUpBarcode("3017624010701", fetcher);
    expect(result.hasCalories).toBe(false);
    expect(result.food).toMatchObject({ name: "Nutella", brand: "Ferrero" });
    expect(result.food.per100g).toEqual("per" in set ? {} : { proteinG: 5 });
    expect(barcodeResponseSchema.parse(result)).toEqual(result);
  });

  it("copes with a product that has a code and nothing else", async () => {
    answerWith({ product: { code: "3017624010701", brands: null, product_name: "" } });
    expect(await lookUpBarcode("3017624010701", fetcher)).toMatchObject({ hasCalories: false, food: { name: "Product 3017624010701", per100g: {} } });
  });

  it("tidies untrusted names and marks nutrition given for prepared food", async () => {
    const product_name = `Soup\u202E\n\u0000 <b>mix</b> ${"x".repeat(200)}`;
    answerWith(offProduct({ "energy-kcal": { unit: "kcal", value: 40, source: "packaging" } }, { product_name }, { preparation: "prepared" }));
    const { food } = await lookUpBarcode("3017624010701", fetcher);
    expect(food.name).toMatch(/^Soup <b>mix<\/b> x+ \(prepared\)$/);
    expect(food.name.length).toBeLessThanOrEqual(80);
  });

  it("rejects a wrong number without contacting anyone", async () => {
    expect(await failure(lookUpBarcode("3017624010702", fetcher))).toMatchObject({ code: "BAD_REQUEST", status: 400 });
    expect(await failure(lookUpBarcode("../../secret", fetcher))).toMatchObject({ code: "BAD_REQUEST" });
    expect(fetcher).not.toHaveBeenCalled();
  });

  it.each([[404, "NOT_FOUND", false], [429, "PROVIDER_BUSY", true], [503, "PROVIDER_ERROR", true]])(
    "explains status %i", async (status, code, retryable) => {
      answerWith(NOT_FOUND, status);
      expect(await failure(lookUpBarcode("3017624010701", fetcher))).toMatchObject({ code, retryable });
    });

  it("treats a web page or a dropped connection as a provider problem", async () => {
    fetcher.mockResolvedValueOnce(new Response("<!DOCTYPE html>"));
    expect(await failure(lookUpBarcode("3017624010701", fetcher))).toMatchObject({ code: "PROVIDER_ERROR" });
    fetcher.mockRejectedValueOnce(new TypeError("network"));
    expect(await failure(lookUpBarcode("3017624010701", fetcher))).toMatchObject({ code: "PROVIDER_ERROR" });
  });

  it("gives up after 8 seconds", async () => {
    const timeout = vi.spyOn(AbortSignal, "timeout").mockReturnValue(AbortSignal.abort());
    fetcher.mockImplementation(async (_url, init) => { init?.signal?.throwIfAborted(); return Response.json({}); });
    expect(await failure(lookUpBarcode("3017624010701", fetcher))).toMatchObject({ code: "TIMEOUT", retryable: true });
    expect(timeout).toHaveBeenCalledWith(8000);
    timeout.mockRestore();
  });
});

// Built from published examples of this endpoint, because the shared demo key was over its
// limit when this was written. The nutrient values of the branded foods are made up.
const nutrient = (nutrientNumber: string, value: number, unitName = "G") => ({ nutrientNumber, unitName, value });
const CHEDDAR = {
  fdcId: 328637, description: "Cheese, cheddar", dataType: "SR Legacy", gtinUpc: null, brandOwner: null, score: 247.24,
  foodNutrients: [nutrient("203", 24.9), nutrient("204", 33.1), nutrient("205", 1.28), nutrient("208", 403, "KCAL")],
};
const BRANDED = {
  fdcId: 1943515, description: "CHEESE", dataType: "Branded", brandName: "FERNDALE FARMSTEAD", brandOwner: "Ferndale Farmstead LLC",
  householdServingFullText: "1 ONZ", servingSize: 28.399999618530273, servingSizeUnit: "g", foodMeasures: [],
  foodNutrients: [nutrient("203", 25), nutrient("204", 32.1), nutrient("208", 393, "KCAL"), nutrient("307", 643, "MG")],
};

describe("searchFoods", () => {
  it("sends the documented request", async () => {
    answerWith({ totalHits: 0, foods: [] });
    expect(await searchFoods(' +"Greek" -yogurt (2%) ', "a key", fetcher)).toEqual([]);
    const [url, init] = fetcher.mock.calls[0] ?? [];
    expect(url).toBe("https://api.nal.usda.gov/fdc/v1/foods/search?api_key=a%20key");
    expect(init?.method).toBe("POST");
    expect(callHeaders().get("User-Agent")).toBe("CalorieDiary/0.1");
    expect(JSON.parse(String(init?.body))).toMatchObject({ query: "greek yogurt 2%", pageSize: 25 });
  });

  it("reads generic and branded foods, leaving unknown values out", async () => {
    answerWith({ foods: [CHEDDAR, BRANDED] });
    const foods = await searchFoods("cheese", "key", fetcher);
    expect(foods).toEqual([
      { source: "usda", sourceId: "328637", name: "Cheese, cheddar", measure: "g", servings: [], per100g: { kcal: 403, proteinG: 24.9, carbsG: 1.28, fatG: 33.1 } },
      {
        source: "usda", sourceId: "1943515", name: "Cheese", brand: "FERNDALE FARMSTEAD", measure: "g",
        // Branded values are already per 100 g and must not be scaled by the serving.
        servings: [{ label: "1 oz", grams: 28.4 }], per100g: { kcal: 393, proteinG: 25, fatG: 32.1, sodiumMg: 643 },
      },
    ]);
    expect(foodSearchResponseSchema.parse({ foods })).toEqual({ foods });
  });

  it("keeps milliliters, other calorie fields, and household measures", async () => {
    answerWith({ foods: [
      { ...BRANDED, fdcId: 1, servingSize: 240, servingSizeUnit: "MLT", householdServingFullText: "1 CUP" },
      { ...CHEDDAR, fdcId: 2, dataType: "Foundation", foodNutrients: [nutrient("957", 90, "KCAL"), nutrient("958", 88, "KCAL")] },
      { ...CHEDDAR, fdcId: 3, dataType: "Survey (FNDDS)", foodNutrients: [nutrient("268", 836.8, "kJ")], foodMeasures: [
        { disseminationText: "1 slice", gramWeight: 21 }, { disseminationText: "Quantity not specified", gramWeight: 21 },
      ] },
      { ...BRANDED, fdcId: 4, servingSizeUnit: "IU", foodNutrients: [{ number: 208, amount: 50 }] },
    ] });
    const [drink, foundation, survey, odd] = await searchFoods("milk", "key", fetcher);
    expect(drink).toMatchObject({ measure: "ml", servings: [{ label: "1 cup", grams: 240 }] });
    expect(foundation?.per100g.kcal).toBe(88);
    expect(survey?.per100g.kcal).toBeCloseTo(200);
    expect(survey?.servings).toEqual([{ label: "1 slice", grams: 21 }]);
    expect(odd).toMatchObject({ servings: [], per100g: { kcal: 50 } });
  });

  it("leaves out foods without calories, broken entries and rows that look identical", async () => {
    answerWith({ foods: [{ ...CHEDDAR, foodNutrients: [nutrient("203", 5)] }, null, { fdcId: "x" }, BRANDED, { ...BRANDED, fdcId: 9 }] });
    expect((await searchFoods("cheese", "key", fetcher)).map((food) => food.sourceId)).toEqual(["1943515"]);
  });

  it("refuses an empty search or a missing key without contacting anyone", async () => {
    expect(await failure(searchFoods(' "+" ', "key", fetcher))).toMatchObject({ code: "BAD_REQUEST" });
    expect(await failure(searchFoods("x".repeat(101), "key", fetcher))).toMatchObject({ code: "BAD_REQUEST" });
    expect(await failure(searchFoods("eggs", undefined, fetcher))).toMatchObject({ code: "SETUP_REQUIRED" });
    expect(fetcher).not.toHaveBeenCalled();
  });

  it.each([[429, "PROVIDER_BUSY", true], [403, "SETUP_REQUIRED", false], [500, "PROVIDER_ERROR", true]])(
    "explains status %i without leaking the key", async (status, code, retryable) => {
      answerWith({ error: { code: "OVER_RATE_LIMIT", message: "key-123" } }, status);
      const error = await failure(searchFoods("eggs", "key-123", fetcher));
      expect(error).toMatchObject({ code, retryable });
      expect(error.message).not.toContain("key-123");
    });
});
