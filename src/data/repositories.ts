import { z } from "zod";
import {
  mealSchema,
  profileSchema,
  savedMealSchema,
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
  between: (from: string, to: string): Promise<Meal[]> =>
    db.meals.where("localDate").between(from, to, true, true).toArray(),
  get: async (id: string): Promise<Meal | null> => (await db.meals.get(id)) ?? null,
  save: (meal: Meal, photo?: Blob) =>
    db.transaction("rw", db.meals, db.photos, async () => {
      await db.meals.put(mealSchema.parse(meal));
      if (photo && meal.photoId) await db.photos.put({ id: meal.photoId, blob: photo });
    }),
  /** Deletes a meal with its photo, and returns the photo so the delete can be undone. */
  remove: (id: string): Promise<Blob | undefined> =>
    db.transaction("rw", db.meals, db.photos, async () => {
      const photoId = (await db.meals.get(id))?.photoId;
      const photo = photoId ? (await db.photos.get(photoId))?.blob : undefined;
      await db.meals.delete(id);
      if (photoId) await db.photos.delete(photoId);
      return photo;
    }),
  photo: async (id: string): Promise<Blob | null> => (await db.photos.get(id))?.blob ?? null,
  /** Which days between two dates (inclusive) have something logged. */
  loggedDays: async (from: string, to: string): Promise<string[]> =>
    (await db.meals.where("localDate").between(from, to, true, true).uniqueKeys()) as string[],
};

/** One favorite per name, so saving the same meal twice keeps one copy. */
const favoriteId = (name: string) => name.trim().toLowerCase();
export const favorites = {
  all: () => db.savedMeals.orderBy("id").toArray(),
  has: async (name: string) => (await db.savedMeals.get(favoriteId(name))) !== undefined,
  save: async ({ name, items }: Pick<Meal, "name" | "items">, now: Date) => {
    await db.savedMeals.put(savedMealSchema.parse({ id: favoriteId(name), name: name.slice(0, 80), items, createdAt: now.toISOString() }));
  },
  remove: (name: string) => db.savedMeals.delete(favoriteId(name)),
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

export const preferences = {
  keepPhotos: async () => (await read("keepPhotos")) !== false,
  setKeepPhotos: (keep: boolean) => db.settings.put({ key: "keepPhotos", value: keep }),
  /** The name of the AI provider the user agreed to, if any. */
  consent: async () => z.string().safeParse(await read("aiConsent")).data ?? null,
  setConsent: (providerName: string | null) => db.settings.put({ key: "aiConsent", value: providerName }),
  accessCode: async () => z.string().safeParse(await read("accessCode")).data ?? "",
  setAccessCode: (code: string) => db.settings.put({ key: "accessCode", value: code }),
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
