import { describe, expect, it } from "vitest";
import {
  checkNutrients, itemNutrients, manualItem, mealName, targetsFor, totalOf, withAmount, withTypedNutrients,
} from "../../src/domain/nutrition";
import type { FoodItem, Targets } from "../../src/domain/types";

const rice = manualItem(
  { id: "1", name: "Rice", unit: "g", amount: 150 },
  { kcal: 195, proteinG: 4.05, carbsG: 42, fatG: 0.45 },
);
const sourced: FoodItem = { ...rice, source: "usda", basis: { kcal: 130, proteinG: 2.7, carbsG: 28, fatG: 0.3 } };

describe("portions", () => {
  it("stores typed numbers per 100 g and gives the same numbers back", () => {
    expect(rice.basis.kcal).toBeCloseTo(130);
    expect(itemNutrients(rice).kcal).toBeCloseTo(195);
  });

  it("scales with the amount", () => {
    const { item } = withAmount(rice, 300);
    expect(itemNutrients(item).kcal).toBeCloseTo(390);
    expect(itemNutrients(item).carbsG).toBeCloseTo(84);
  });

  it("handles servings", () => {
    const soup = manualItem({ id: "2", name: "Soup", unit: "serving", amount: 2 }, { kcal: 300 });
    expect(soup.basis.kcal).toBe(150);
    expect(itemNutrients(withAmount(soup, 0.5).item).kcal).toBe(75);
  });

  it("keeps typed numbers as overrides on sourced foods until the amount changes", () => {
    const edited = withTypedNutrients(sourced, { kcal: 250 });
    expect(edited.basis.kcal).toBe(130);
    expect(itemNutrients(edited)).toMatchObject({ kcal: 250, carbsG: 42 });
    const resized = withAmount(edited, 100);
    expect(resized.clearedOverrides).toBe(true);
    expect(itemNutrients(resized.item).kcal).toBe(130);
    expect(withAmount(sourced, 100).clearedOverrides).toBe(false);
  });
});

describe("totals", () => {
  it("adds unrounded values", () => {
    const bites = Array.from({ length: 10 }, (_, i) =>
      manualItem({ id: String(i), name: "Bite", unit: "serving", amount: 1 }, { kcal: 0.4, proteinG: 0, carbsG: 0, fatG: 0 }));
    expect(totalOf(bites).kcal).toBeCloseTo(4);
  });

  it("counts foods with unknown macros instead of hiding them", () => {
    const bar = manualItem({ id: "2", name: "Bar", unit: "serving", amount: 1 }, { kcal: 200, proteinG: 10 });
    expect(itemNutrients(bar).fatG).toBeUndefined();
    expect(totalOf([rice, bar])).toMatchObject({ foodsMissingMacros: 1 });
    expect(totalOf([rice, bar]).kcal).toBeCloseTo(395);
    expect(totalOf([])).toMatchObject({ kcal: 0, foodsMissingMacros: 0 });
  });
});

describe("targets history", () => {
  const at = (effectiveFrom: string, kcal: number): Targets =>
    ({ effectiveFrom, kcal, proteinG: 1, carbsG: 1, fatG: 1, isCustom: false });
  const all = [at("2026-03-10", 1900), at("2026-03-01", 2200)];

  it("does not rewrite past days", () => {
    expect(targetsFor(all, "2026-03-09")?.kcal).toBe(2200);
    expect(targetsFor(all, "2026-03-10")?.kcal).toBe(1900);
    expect(targetsFor(all, "2026-02-01")?.kcal).toBe(2200);
    expect(targetsFor([], "2026-02-01")).toBeUndefined();
  });
});

describe("checks", () => {
  it("flags impossible or inconsistent numbers", () => {
    expect(checkNutrients({ kcal: 500, proteinG: 60, carbsG: 50, fatG: 10 }, 100)).toBe("macros_exceed_weight");
    expect(checkNutrients({ kcal: 500, proteinG: 10, carbsG: 10, fatG: 5 }, 300)).toBe("kcal_mismatch");
    expect(checkNutrients({ kcal: 0, proteinG: 10, carbsG: 10, fatG: 5 })).toBe("kcal_mismatch");
  });

  it("asks about a single food above 2,000 kcal", () => {
    expect(checkNutrients({ kcal: 2001 })).toBe("very_large");
  });

  it("stays quiet for normal, small or partly unknown foods", () => {
    expect(checkNutrients({ kcal: 195, proteinG: 4, carbsG: 42, fatG: 0.5 }, 150)).toBeNull();
    expect(checkNutrients({ kcal: 5, proteinG: 1, carbsG: 4, fatG: 0 })).toBeNull();
    expect(checkNutrients({ kcal: 500, proteinG: 10 }, 300)).toBeNull();
  });
});

it("names meals from their foods", () => {
  const named = (...names: string[]) => mealName(names.map((name) => ({ name })));
  expect(named("Eggs")).toBe("Eggs");
  expect(named("Eggs", "Toast ")).toBe("Eggs and Toast");
  expect(named("Eggs", "Toast", "Jam", "Tea")).toBe("Eggs, Toast and 2 more");
});
