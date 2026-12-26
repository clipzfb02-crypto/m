import { describe, expect, it } from "vitest";
import type { FoodResult } from "../../shared/foods";
import { expandUpcE, normalizeBarcode } from "../../src/domain/barcode";
import { foodItemFrom } from "../../src/domain/foodItem";
import { itemNutrients } from "../../src/domain/nutrition";
import { foodItemSchema } from "../../src/domain/types";

describe("normalizeBarcode", () => {
  it.each([
    ["EAN-13", "3017624010701", "3017624010701"],
    ["EAN-13 typed with spaces", " 3 017624 010701 ", "3017624010701"],
    ["UPC-A", "049000028904", "0049000028904"],
    ["UPC-A already padded", "0049000028904", "0049000028904"],
    ["EAN-8", "20047214", "20047214"],
    ["UPC-E", "04252614", "0042100005264"],
  ])("reads %s", (_kind, typed, expected) => {
    const code = normalizeBarcode(typed);
    expect(code).toBe(expected);
    expect(normalizeBarcode(code ?? "")).toBe(expected);
  });

  it.each(["3017624010702", "049000028905", "20047215", "04252615", "301762401070", "123", "", "3017624x10701", "https://example.com"])(
    "rejects %j", (typed) => expect(normalizeBarcode(typed)).toBeUndefined());

  it("catches every single wrong digit", () => {
    const good = "3017624010701";
    for (let i = 0; i < good.length; i += 1) {
      const wrong = good.slice(0, i) + ((Number(good[i]) + 3) % 10) + good.slice(i + 1);
      expect(normalizeBarcode(wrong)).toBeUndefined();
    }
  });
});

describe("expandUpcE", () => {
  // One example for each rule the sixth digit selects.
  it.each([
    ["04252614", "042100005264"],
    ["01234531", "012300000451"],
    ["01234543", "012340000053"],
    ["01234565", "012345000065"],
  ])("expands %s", (short, full) => expect(expandUpcE(short)).toBe(full));

  it("rejects other number systems", () => expect(expandUpcE("20047214")).toBeUndefined());
});

it("makes a food item that keeps its source and leaves unknown values unknown", () => {
  const food: FoodResult = {
    source: "usda", sourceId: "123", name: "Bread", brand: "Baker", measure: "g",
    servings: [{ label: "1 slice", grams: 40 }], per100g: { kcal: 250, proteinG: 9 },
  };
  const item = foodItemFrom(food, 40);
  expect(foodItemSchema.parse(item)).toMatchObject({ name: "Bread", unit: "g", amount: 40, source: "usda", sourceId: "123" });
  expect(itemNutrients(item)).toEqual({ kcal: 100, proteinG: 3.6 });
});
