import { describe, expect, it } from "vitest";
import { checkEstimate, estimateSchema, type Estimate } from "../../shared/estimate";
import { DEMO_ESTIMATE } from "../../worker/demo";

const change = (edit: (e: Estimate) => void) => {
  const copy = structuredClone(DEMO_ESTIMATE);
  edit(copy);
  return checkEstimate(copy);
};
const first = (result: ReturnType<typeof checkEstimate>) => ("estimate" in result ? result.estimate.items[0] : undefined);

describe("estimate checks", () => {
  it("accepts the demo data unchanged", () => {
    expect(estimateSchema.safeParse(DEMO_ESTIMATE).success).toBe(true);
    expect(checkEstimate(DEMO_ESTIMATE)).toEqual({ estimate: DEMO_ESTIMATE });
  });

  it("rejects impossible foods, including ones an answer would add", () => {
    expect(change((e) => { Object.assign(e.items[0]?.per100g ?? {}, { proteinG: 60, carbsG: 60 }); })).toHaveProperty("problem");
    expect(change((e) => { Object.assign(e.questions[0]?.options[1]?.adds[0]?.per100g ?? {}, { carbsG: 50 }); })).toHaveProperty("problem");
    expect(change((e) => { e.items = []; })).toHaveProperty("problem");
  });

  it("puts a muddled range in order", () => {
    expect(first(change((e) => { Object.assign(e.items[0] ?? {}, { gramsLow: 120, grams: 90, gramsHigh: 100 }); })))
      .toMatchObject({ gramsLow: 90, grams: 100, gramsHigh: 120 });
  });

  it("lowers confidence when calories and macros disagree", () => {
    expect(first(change((e) => { Object.assign(e.items[0]?.per100g ?? {}, { kcal: 400 }); }))?.confidence).toBe("low");
  });

  it("drops effects on missing foods, then questions with no effect", () => {
    const result = change((e) => { Object.assign(e.questions[1]?.options[1]?.changes[0] ?? {}, { item: 9 }); });
    expect("estimate" in result && result.estimate.questions.map((q) => q.question)).toEqual(["How were the eggs cooked?"]);
  });

  it("makes the first answer mean 'as estimated'", () => {
    const result = change((e) => { e.questions[1]?.options[0]?.changes.push({ item: 0, multiplier: 3 }); });
    expect("estimate" in result && result.estimate.questions[1]?.options[0]?.changes).toEqual([]);
  });

  it("returns nothing for a photo without food", () => {
    expect(change((e) => { e.isFood = false; })).toEqual({ estimate: { isFood: false, items: [], questions: [] } });
  });
});
