import { describe, expect, it } from "vitest";
import { changeAnswer, changeText, choosePortion, formFromDatabase, formsFromEstimate, kcalRange, portionOf, toItem, type FoodForm } from "../../src/features/meal/form";
import { DEMO_ESTIMATE } from "../../worker/demo";

const [oil, bread] = DEMO_ESTIMATE.questions as [(typeof DEMO_ESTIMATE.questions)[0], (typeof DEMO_ESTIMATE.questions)[0]];
const forms = () => formsFromEstimate(DEMO_ESTIMATE, "ai_photo");
const at = (list: FoodForm[], i: number) => list[i] as FoodForm;
const amounts = (list: FoodForm[]) => list.map((form) => toItem(form).amount);

describe("answers to questions", () => {
  it("add, swap and remove a food", () => {
    const teaspoon = changeAnswer(forms(), oil, 0, 0, 1, "ai_photo");
    expect(teaspoon.map((f) => f.name)).toEqual(["Fried eggs", "Toast", "Butter", "Cooking oil"]);
    const tablespoon = changeAnswer(teaspoon, oil, 0, 1, 2, "ai_photo");
    expect(amounts(tablespoon)).toEqual([100, 60, 10, 13.5]);
    expect(amounts(changeAnswer(tablespoon, oil, 0, 2, 0, "ai_photo"))).toEqual([100, 60, 10]);
  });

  it("change one food and undo exactly, keeping the user's portion", () => {
    const halved = forms().map((f, i) => (i === 1 ? choosePortion(f, 0.5) : f));
    const thick = changeAnswer(halved, bread, 1, 0, 1, "ai_photo");
    expect(toItem(at(thick, 1)).amount).toBeCloseTo(45);
    expect(portionOf(at(thick, 1))).toBe(0.5);
    let flipped = thick;
    for (let i = 0; i < 50; i += 1) flipped = changeAnswer(changeAnswer(flipped, bread, 1, 1, 0, "ai_photo"), bread, 1, 0, 1, "ai_photo");
    expect(toItem(at(flipped, 1)).amount).toBeCloseTo(45, 6);
  });

  it("still works when the food was removed", () => {
    expect(changeAnswer([at(forms(), 0)], bread, 1, 0, 1, "ai_photo")).toHaveLength(1);
  });
});

describe("database foods", () => {
  const cola = { source: "open_food_facts" as const, sourceId: "1", name: "Cola", measure: "ml" as const, servings: [{ label: "1 can", grams: 330 }], per100g: { kcal: 42, carbsG: 10.6 } };

  it("start at the usual serving and keep milliliters", () => {
    const item = toItem(formFromDatabase({ hasCalories: true, food: cola }));
    expect(item).toMatchObject({ amount: 330, measure: "ml", source: "open_food_facts", sourceId: "1" });
    expect(item.basis).toEqual({ kcal: 42, carbsG: 10.6 });
  });

  it("without calories, ask for them instead of assuming zero", () => {
    const form = formFromDatabase({ hasCalories: false, food: { ...cola, per100g: { carbsG: 0 } } });
    expect(form).toMatchObject({ name: "Cola", kcal: "", carbsG: "0", proteinG: "", unit: "g", amount: "100" });
    expect(form.note).toContain("no calories");
  });
});

describe("estimated foods", () => {
  it("remember what the AI said, for learning from corrections", () => {
    const item = toItem(changeText(at(forms(), 1), "amount", "90"));
    expect(item).toMatchObject({ amount: 90, estimate: { name: "Toast", amount: 60 }, source: "ai_photo" });
  });

  it("keep typed numbers as overrides, then say so when the amount replaces them", () => {
    const typed = changeText(at(forms(), 1), "kcal", "200");
    expect(toItem(typed)).toMatchObject({ basis: { kcal: 290 }, overrides: { kcal: 200 } });
    const resized = choosePortion(typed, 2);
    expect(resized).toMatchObject({ kcal: "348", overridesCleared: true });
  });

  it("show a range that scales with portions and closes once amounts are typed", () => {
    const range = kcalRange(forms());
    expect(range?.low).toBeCloseTo(90 * 1.96 + 50 * 2.9 + 5 * 7.17);
    expect(kcalRange(forms().map((f) => choosePortion(f, 2)))?.low).toBeCloseTo((range?.low ?? 0) * 2);
    expect(kcalRange(forms().map((f) => changeText(f, "amount", "50")))).toBeUndefined();
  });
});
