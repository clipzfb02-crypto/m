import { describe, expect, it } from "vitest";
import { createPlan, maxLossRate, restingEnergy, splitMacros, type PlanInput } from "../../src/domain/energy";
import { kcalFromMacros } from "../../src/domain/nutrition";

const man: PlanInput = {
  formulaSex: "male", weightKg: 80, heightCm: 180, age: 30, activity: "moderate",
  goal: "maintain", rateKgPerWeek: 0, proteinPerKg: 1.6, needsProfessionalAdvice: false,
};
const woman: PlanInput = { ...man, formulaSex: "female", weightKg: 65, heightCm: 165, age: 28, activity: "light" };

function planFor(input: PlanInput) {
  const result = createPlan(input);
  if ("problem" in result) throw new Error(result.problem);
  return result.plan;
}

describe("energy", () => {
  it("matches the reference values in the spec", () => {
    expect(restingEnergy("male", 80, 180, 30)).toBe(1780);
    expect(restingEnergy("female", 65, 165, 28)).toBe(1380.25);
    expect(planFor(man).daily).toBeCloseTo(2759, 6);
    expect(planFor(woman).daily).toBeCloseTo(1897.84, 2);
  });

  it("subtracts 550 kcal a day to lose 0.5 kg a week, and adds it to gain", () => {
    expect(planFor({ ...man, goal: "lose", rateKgPerWeek: 0.5 }).kcal).toBe(2209);
    expect(planFor({ ...man, goal: "gain", rateKgPerWeek: 0.5 }).kcal).toBe(3309);
  });

  it("ignores a leftover rate when maintaining", () => {
    expect(planFor({ ...man, rateKgPerWeek: 0.5 }).kcal).toBe(2759);
  });
});

describe("safety limits", () => {
  it.each([["male", 1500], ["female", 1200]] as const)("never plans below the %s floor", (formulaSex, floor) => {
    const plan = planFor({
      ...woman, formulaSex, weightKg: 60, heightCm: 160, age: 60, activity: "sedentary", goal: "lose", rateKgPerWeek: 0.6,
    });
    expect(plan.kcal).toBe(floor);
    expect(plan.floored).toBe(true);
  });

  it("applies the floor even when maintaining", () => {
    const plan = planFor({ ...woman, weightKg: 40, heightCm: 145, age: 85, activity: "sedentary" });
    expect(plan.daily).toBeLessThan(1200);
    expect(plan.kcal).toBe(1200);
  });

  it("limits loss to 1% of body weight and 1 kg", () => {
    expect(maxLossRate(60)).toBeCloseTo(0.6);
    expect(maxLossRate(150)).toBe(1);
    const plan = planFor({ ...man, weightKg: 70, goal: "lose", rateKgPerWeek: 1 });
    expect(plan.rateKgPerWeek).toBeCloseTo(0.7);
    expect(plan.rateLimited).toBe(true);
  });

  it("refuses a plan when it should not make one", () => {
    expect(createPlan({ ...man, age: 17 })).toEqual({ problem: "under_18" });
    expect(createPlan({ ...man, needsProfessionalAdvice: true })).toEqual({ problem: "needs_advice" });
    const underweight = { ...man, weightKg: 55 };
    expect(createPlan({ ...underweight, goal: "lose", rateKgPerWeek: 0.25 })).toEqual({ problem: "underweight" });
    expect(createPlan({ ...underweight, goal: "gain", rateKgPerWeek: 0.25 })).toHaveProperty("plan");
  });
});

describe("macros", () => {
  it("uses protein per kg, 30% fat and the rest as carbs", () => {
    const macros = splitMacros(2209, 80, 1.6);
    expect(macros?.proteinG).toBeCloseTo(128);
    expect(macros?.fatG).toBeCloseTo(73.63, 2);
    expect(macros?.carbsG).toBeCloseTo(258.575, 3);
    expect(macros && kcalFromMacros(macros)).toBeCloseTo(2209);
  });

  it("reduces protein, then fat, then gives up", () => {
    expect(splitMacros(1500, 180, 1.6)).toMatchObject({ proteinG: 216, fatG: 50, reduced: true });
    const lowFat = splitMacros(1500, 240, 1.6);
    expect(lowFat?.fatG).toBeCloseTo(33.33, 2);
    expect(splitMacros(1200, 300, 1.6)).toBeNull();
  });
});
