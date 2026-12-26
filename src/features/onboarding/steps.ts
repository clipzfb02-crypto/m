import { maxLossRate } from "../../domain/energy";
import { profileSchema, weightSchema, type Profile, type Units } from "../../domain/types";
import { lbToKg } from "../../domain/units";
import type { Draft } from "../../data/repositories";

export const STEPS = ["goal", "birth-date", "sex", "height", "weight", "activity", "rate", "safety", "plan"] as const;
export type Step = (typeof STEPS)[number];

export const stepsFor = (draft: Draft): Step[] =>
  STEPS.filter((step) => step !== "rate" || draft.goal !== "maintain");

const fits = (schema: { safeParse: (v: unknown) => { success: boolean } }, value: unknown) =>
  schema.safeParse(value).success;

/** What is wrong with a step's answer, or undefined if it's complete. */
export function stepError(step: Step, draft: Draft, today: string): string | undefined {
  switch (step) {
    case "goal":
      return draft.goal ? undefined : "Choose a goal";
    case "birth-date":
      return draft.birthDate && draft.birthDate >= "1900-01-01" && draft.birthDate <= today
        ? undefined
        : "Enter your date of birth";
    case "sex":
      return draft.formulaSex ? undefined : "Choose one";
    case "height":
      return fits(profileSchema.shape.heightCm, draft.heightCm)
        ? undefined
        : draft.units === "imperial" ? "Enter 3 ft 4 in to 8 ft 2 in" : "Enter 100 to 250 cm";
    case "weight":
      return fits(weightSchema.shape.kg, draft.weightKg)
        ? undefined
        : draft.units === "imperial" ? "Enter 67 to 771 lb" : "Enter 30 to 350 kg";
    case "activity":
      return draft.activity ? undefined : "Choose the closest match";
    case "rate":
      return draft.rateKgPerWeek ? undefined : "Choose a pace";
    case "safety":
      return draft.needsProfessionalAdvice === undefined ? "Choose one" : undefined;
    case "plan":
      return undefined;
  }
}

/** Paces to offer. Loss is limited to the safe rate for this body weight. */
export function rateOptions(goal: Profile["goal"], weightKg: number, units: Units) {
  const paces = units === "metric" ? [0.25, 0.5, 0.75, 1] : [0.5, 1, 1.5, 2];
  const limit = goal === "lose" ? maxLossRate(weightKg) : 0.5;
  return paces
    .map((pace) => ({ kg: units === "metric" ? pace : lbToKg(pace), label: `${pace} ${units === "metric" ? "kg" : "lb"} a week` }))
    .filter((option) => option.kg <= limit + 1e-9);
}
