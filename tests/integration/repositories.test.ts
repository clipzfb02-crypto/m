import "fake-indexeddb/auto";
import Dexie from "dexie";
import { beforeEach, describe, expect, it } from "vitest";
import { db, DiaryDb } from "../../src/data/db";
import { drafts, meals, profiles, savePlan, targets, weights } from "../../src/data/repositories";
import { manualItem } from "../../src/domain/nutrition";
import type { Meal, Profile, Targets } from "../../src/domain/types";

const meal = (id: string, localDate: string, time = "12:00"): Meal => ({
  id, localDate, slot: "lunch", name: "Soup",
  loggedAt: `${localDate}T${time}:00.000Z`, createdAt: `${localDate}T12:00:00.000Z`, updatedAt: `${localDate}T12:00:00.000Z`,
  items: [manualItem({ id: "i", name: "Soup", unit: "serving", amount: 1 }, { kcal: 200 })],
});
const plan: Targets = { effectiveFrom: "2026-12-26", kcal: 2000, proteinG: 120, carbsG: 230, fatG: 67, isCustom: false };
const profile: Profile = {
  birthDate: "1996-01-01", formulaSex: "male", heightCm: 180, activity: "light",
  goal: "maintain", rateKgPerWeek: 0, proteinPerKg: 1.6, units: "metric",
};

beforeEach(async () => {
  await db.delete();
  await db.open();
});

describe("meals", () => {
  it("lists one day in time order and finds logged days", async () => {
    await meals.save(meal("late", "2026-12-25", "18:00"));
    await meals.save(meal("early", "2026-12-25", "08:00"));
    await meals.save(meal("other", "2026-12-24"));
    expect((await meals.onDate("2026-12-25")).map((m) => m.id)).toEqual(["early", "late"]);
    expect(await meals.loggedDays("2026-12-21", "2026-12-27")).toEqual(["2026-12-24", "2026-12-25"]);
  });

  it("deletes and restores", async () => {
    const saved = meal("a", "2026-12-25");
    await meals.save(saved);
    await meals.remove("a");
    expect(await meals.get("a")).toBeNull();
    await meals.save(saved);
    expect(await meals.get("a")).toEqual(saved);
  });

  it("refuses broken data", async () => {
    await expect(meals.save({ ...meal("a", "2026-12-25"), items: [] })).rejects.toThrow();
    await expect(meals.save(meal("a", "2026-02-30"))).rejects.toThrow();
    expect(await db.meals.count()).toBe(0);
  });
});

describe("photos", () => {
  it("are deleted with their meal and come back with it", async () => {
    const saved = { ...meal("a", "2026-12-25"), photoId: "p" };
    await meals.save(saved, new Blob(["pixels"]));
    const photo = await meals.remove("a");
    expect(await meals.photo("p")).toBeNull();
    await meals.save(saved, photo);
    expect(await meals.photo("p")).not.toBeNull();
  });

  it("are not kept if the meal is invalid", async () => {
    await expect(meals.save({ ...meal("a", "2026-12-25"), photoId: "p", items: [] }, new Blob(["x"]))).rejects.toThrow();
    expect(await db.photos.count()).toBe(0);
  });
});

it("upgrades a version 1 diary without losing anything", async () => {
  const old = new Dexie("old-diary");
  old.version(1).stores({ meals: "id, localDate", targets: "effectiveFrom", weights: "id, &localDate", settings: "key" });
  await old.table("meals").put(meal("a", "2026-12-25"));
  await old.table("targets").put(plan);
  old.close();
  const upgraded = new DiaryDb("old-diary");
  expect(await upgraded.meals.toArray()).toEqual([meal("a", "2026-12-25")]);
  expect(await upgraded.targets.toArray()).toEqual([plan]);
  await upgraded.photos.put({ id: "p", blob: new Blob(["x"]) });
  await upgraded.delete();
});

describe("plans", () => {
  it("saves everything together and clears the draft", async () => {
    await drafts.update({ goal: "lose" });
    await drafts.update({ heightCm: 180 });
    expect(await drafts.get()).toEqual({ goal: "lose", heightCm: 180 });
    await savePlan({ targets: plan, profile, weightKg: 80 });
    expect(await profiles.get()).toEqual(profile);
    expect((await weights.latest())?.kg).toBe(80);
    expect(await drafts.get()).toEqual({});
  });

  it("replaces a same-day plan and weight rather than duplicating them", async () => {
    await savePlan({ targets: plan, profile, weightKg: 80 });
    await savePlan({ targets: { ...plan, kcal: 1900 }, profile, weightKg: 79 });
    expect((await targets.all()).map((t) => t.kcal)).toEqual([1900]);
    expect(await db.weights.count()).toBe(1);
  });

  it("changes nothing if any part is invalid", async () => {
    await expect(savePlan({ targets: plan, profile, weightKg: 5 })).rejects.toThrow();
    expect(await targets.all()).toEqual([]);
    expect(await profiles.get()).toBeNull();
  });
});
