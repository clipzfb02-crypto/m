import { z } from "zod";
import {
  mealSchema,
  profileSchema,
  targetsSchema,
  weightSchema,
  type Meal,
  type Profile,
  type Targets,
  type WeightEntry,
} from "../domain/types";
import { newId } from "../domain/id";
import { db } from "./db";

export const meals = {
  onDate: async (localDate: string): Promise<Meal[]> =>
    (await db.meals.where("localDate").equals(localDate).toArray()).sort(
      (a, b) => a.loggedAt.localeCompare(b.loggedAt) || a.createdAt.localeCompare(b.createdAt),
    ),
  get: async (id: string): Promise<Meal | null> => (await db.meals.get(id)) ?? null,
  save: async (meal: Meal) => {
    await db.meals.put(mealSchema.parse(meal));
  },
  remove: (id: string) => db.meals.delete(id),
  /** Which days between two dates (inclusive) have something logged. */
  loggedDays: async (from: string, to: string): Promise<string[]> =>
    (await db.meals.where("localDate").between(from, to, true, true).uniqueKeys()) as string[],
};

export const targets = {
  all: () => db.targets.toArray(),
  save: async (value: Targets) => {
    await db.targets.put(targetsSchema.parse(value));
  },
};

export const weights = {
  latest: async (): Promise<WeightEntry | null> => (await db.weights.orderBy("localDate").last()) ?? null,
};

const read = async (key: string) => (await db.settings.get(key))?.value;

export const profiles = {
  get: async (): Promise<Profile | null> => profileSchema.safeParse(await read("profile")).data ?? null,
  save: async (profile: Profile) => {
    await db.settings.put({ key: "profile", value: profileSchema.parse(profile) });
  },
};

/** Answers so far, so onboarding survives the app being closed. */
export const draftSchema = profileSchema
  .extend({ weightKg: weightSchema.shape.kg, needsProfessionalAdvice: z.boolean() })
  .partial();
export type Draft = z.infer<typeof draftSchema>;

export const drafts = {
  get: async (): Promise<Draft> => draftSchema.safeParse(await read("draft")).data ?? {},
  update: (patch: Draft) =>
    db.transaction("rw", db.settings, async () => {
      await db.settings.put({ key: "draft", value: { ...(await drafts.get()), ...patch } });
    }),
  clear: () => db.settings.delete("draft"),
};

/** Saves a finished plan in one step, so a failure can't leave half of it behind. */
export function savePlan(plan: { targets: Targets; profile?: Profile; weightKg?: number }): Promise<void> {
  return db.transaction("rw", db.targets, db.settings, db.weights, async () => {
    await targets.save(plan.targets);
    if (plan.profile) await profiles.save(plan.profile);
    if (plan.weightKg !== undefined) {
      const localDate = plan.targets.effectiveFrom;
      const sameDay = await db.weights.where("localDate").equals(localDate).first();
      await db.weights.put(
        weightSchema.parse({ id: sameDay?.id ?? newId(), localDate, kg: plan.weightKg }),
      );
    }
    await drafts.clear();
  });
}
