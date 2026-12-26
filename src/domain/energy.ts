import type { Profile, TargetValues } from "./types";

export const ACTIVITY_FACTOR: Record<Profile["activity"], number> = {
  sedentary: 1.2,
  light: 1.375,
  moderate: 1.55,
  very: 1.725,
  extra: 1.9,
};
export const KCAL_FLOOR: Record<Profile["formulaSex"], number> = { male: 1500, female: 1200 };
export const KCAL_PER_KG = 7700;
export const MIN_BMI = 18.5;
export const ADULT_AGE = 18;

/** Mifflin-St Jeor */
export function restingEnergy(sex: Profile["formulaSex"], kg: number, cm: number, age: number): number {
  return 10 * kg + 6.25 * cm - 5 * age + (sex === "male" ? 5 : -161);
}

export function bmi(kg: number, cm: number): number {
  return kg / (cm / 100) ** 2;
}

/** Fastest weight loss the app will plan: 1% of body weight a week, never above 1 kg. */
export function maxLossRate(kg: number): number {
  return Math.min(1, kg * 0.01);
}

export function splitMacros(
  kcal: number,
  kg: number,
  proteinPerKg: number,
): (Omit<TargetValues, "kcal"> & { reduced: boolean }) | null {
  const attempts = [
    { perKg: proteinPerKg, fatShare: 0.3 },
    { perKg: 1.2, fatShare: 0.3 },
    { perKg: 1.2, fatShare: 0.2 },
  ];
  for (const [index, { perKg, fatShare }] of attempts.entries()) {
    const proteinG = perKg * kg;
    const fatG = (kcal * fatShare) / 9;
    const carbsG = (kcal - proteinG * 4 - fatG * 9) / 4;
    if (carbsG >= 0) return { proteinG, fatG, carbsG, reduced: index > 0 };
  }
  return null;
}

export interface PlanInput extends Omit<Profile, "birthDate" | "units"> {
  age: number;
  weightKg: number;
  needsProfessionalAdvice: boolean;
}

export interface Plan extends TargetValues {
  resting: number;
  daily: number;
  /** Signed daily change actually asked for, before the safety floor. */
  change: number;
  requestedKcal: number;
  rateKgPerWeek: number;
  rateLimited: boolean;
  floored: boolean;
  macrosReduced: boolean;
}

export type PlanProblem = "under_18" | "needs_advice" | "underweight" | "too_low_for_macros";

export function createPlan(input: PlanInput): { plan: Plan } | { problem: PlanProblem } {
  if (input.age < ADULT_AGE) return { problem: "under_18" };
  if (input.needsProfessionalAdvice) return { problem: "needs_advice" };
  if (input.goal === "lose" && bmi(input.weightKg, input.heightCm) < MIN_BMI) {
    return { problem: "underweight" };
  }

  const resting = restingEnergy(input.formulaSex, input.weightKg, input.heightCm, input.age);
  const daily = resting * ACTIVITY_FACTOR[input.activity];

  const limit = input.goal === "lose" ? maxLossRate(input.weightKg) : 1;
  const rate = input.goal === "maintain" ? 0 : Math.min(input.rateKgPerWeek, limit);
  const direction = input.goal === "lose" ? -1 : 1;
  const change = rate === 0 ? 0 : (direction * rate * KCAL_PER_KG) / 7;

  const requestedKcal = daily + change;
  const floor = KCAL_FLOOR[input.formulaSex];
  const kcal = Math.round(Math.max(requestedKcal, floor));
  const macros = splitMacros(kcal, input.weightKg, input.proteinPerKg);
  if (!macros) return { problem: "too_low_for_macros" };

  return {
    plan: {
      kcal,
      proteinG: Math.round(macros.proteinG),
      carbsG: Math.round(macros.carbsG),
      fatG: Math.round(macros.fatG),
      resting,
      daily,
      change,
      requestedKcal,
      rateKgPerWeek: rate,
      rateLimited: input.goal !== "maintain" && input.rateKgPerWeek > limit,
      floored: requestedKcal < floor,
      macrosReduced: macros.reduced,
    },
  };
}
