import "fake-indexeddb/auto";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { backupStatus, createBackup, readBackup, restoreBackup, type Backup } from "../../src/data/backup";
import { db } from "../../src/data/db";
import { drafts, meals, preferences, profiles } from "../../src/data/repositories";
import { manualItem, totalOfMeals } from "../../src/domain/nutrition";
import type { Meal, Profile, Targets } from "../../src/domain/types";

const meal = (id: string, changes: Partial<Meal> = {}): Meal => ({
  id, localDate: "2026-12-25", slot: "lunch", name: "Soup",
  loggedAt: "2026-12-25T17:00:00.000Z", createdAt: "2026-12-25T17:00:00.000Z", updatedAt: "2026-12-25T17:00:00.000Z",
  items: [
    manualItem({ id: "i", name: 'Soup "à la" maison\n🍲', unit: "g", amount: 333 }, { kcal: 200.123, proteinG: 7 }),
    { ...manualItem({ id: "j", name: "Bread", unit: "serving", amount: 1.5 }, { kcal: 90 }), source: "demo", overrides: { kcal: 95 } },
  ],
  ...changes,
});
const target = (effectiveFrom: string, kcal: number): Targets =>
  ({ effectiveFrom, kcal, proteinG: 120, carbsG: 230, fatG: 67, isCustom: false });
const profile: Profile = {
  birthDate: "1996-01-01", formulaSex: "male", heightCm: 180, activity: "light",
  goal: "maintain", rateKgPerWeek: 0, proteinPerKg: 1.6, units: "metric",
};
/** Longer than one encoded piece, and every byte value appears. */
const pixels = Uint8Array.from({ length: 60_001 }, (_, i) => (i * 7) % 256);
const photo = () => new Blob([pixels], { type: "image/jpeg" });

async function fillDiary() {
  await meals.save(meal("a", { photoId: "p1" }), photo());
  await meals.save(meal("b", { localDate: "2026-12-20", photoId: "p2" }), new Blob(["second"], { type: "image/jpeg" }));
  await meals.save(meal("c"));
  await db.targets.bulkPut([target("2026-12-01", 2000), target("2026-12-20", 1900)]);
  await db.weights.bulkPut([{ id: "w1", localDate: "2026-12-01", kg: 80 }, { id: "w2", localDate: "2026-12-26", kg: 79.4 }]);
  await db.water.put({ id: "h", localDate: "2026-12-25", ml: 250 });
  await db.savedMeals.put({ id: "s", name: "Usual", items: meal("x").items, createdAt: "2026-12-25T17:00:00.000Z" });
  await profiles.save(profile);
}

const clear = () => Promise.all(db.tables.map((table) => table.clear()));
async function everything() {
  const photos = await db.photos.toArray();
  return {
    meals: await db.meals.toArray(),
    targets: await db.targets.toArray(),
    weights: await db.weights.toArray(),
    water: await db.water.toArray(),
    savedMeals: await db.savedMeals.toArray(),
    profile: await profiles.get(),
    photos: await Promise.all(photos.map(async ({ id, blob }) => ({ id, type: blob.type, bytes: new Uint8Array(await blob.arrayBuffer()) }))),
  };
}

const text = async (includePhotos = true) => (await createBackup({ includePhotos })).file.text();
async function read(file: string | Blob): Promise<Backup> {
  const result = await readBackup(new Blob([file]));
  if (!result.ok) throw new Error(result.message);
  return result.backup;
}
async function problem(file: string) {
  const result = await readBackup(new Blob([file]));
  return result.ok ? null : { reason: result.reason, message: result.message };
}

beforeEach(async () => {
  await db.delete();
  await db.open();
});

describe("round trip", () => {
  it.each(["merge", "replace"] as const)("gives equal data and totals on an empty device (%s)", async (mode) => {
    await fillDiary();
    const before = await everything();
    const file = await text();
    await clear();
    await restoreBackup(await read(file), mode);
    const after = await everything();
    expect(after).toEqual(before);
    expect(totalOfMeals(after.meals)).toEqual(totalOfMeals(before.meals));
  });

  it("is ordinary JSON, and still reads after being reformatted", async () => {
    await fillDiary();
    const before = await everything();
    const json = JSON.parse(await text()) as { photos: unknown[] };
    expect(json.photos).toHaveLength(2);
    for (const file of [JSON.stringify(json), JSON.stringify(json, null, 2), (await text()).replaceAll("\n", "\r\n")]) {
      await clear();
      await restoreBackup(await read(file), "replace");
      expect(await everything()).toEqual(before);
    }
  });

  it("describes the file", async () => {
    await fillDiary();
    const result = await readBackup((await createBackup({ includePhotos: true })).file);
    expect(result).toMatchObject({
      ok: true,
      summary: { meals: 3, weights: 2, water: 1, savedMeals: 1, photos: 2, days: { from: "2026-12-01", to: "2026-12-26" } },
    });
  });

  it("copes with an empty diary and with hundreds of photos", async () => {
    expect((await read(await text())).photos).toEqual([]);
    await db.meals.bulkPut(Array.from({ length: 300 }, (_, i) => meal(`m${i}`, { photoId: `p${i}` })));
    await db.photos.bulkPut(Array.from({ length: 300 }, (_, i) => ({ id: `p${i}`, blob: photo() })));
    expect((await read((await createBackup({ includePhotos: true })).file)).photos).toHaveLength(300);
  });
});

it("never exports the access code, AI consent or unfinished answers", async () => {
  await fillDiary();
  await preferences.setAccessCode("secret-code");
  await preferences.setConsent("Provider X");
  await drafts.update({ heightCm: 187 });
  const file = await text();
  expect(file).not.toMatch(/secret-code|Provider X|187|accessCode|aiConsent|draft/);
});

describe("files it refuses", () => {
  it("says which kind of problem it is", async () => {
    await fillDiary();
    const file = await text();
    expect((await problem("hello"))?.reason).toBe("not_a_backup");
    expect((await problem(""))?.reason).toBe("not_a_backup");
    expect((await problem('{"name":"something else"}'))?.reason).toBe("not_a_backup");
    expect((await problem(file.replace('"version":1', '"version":2')))?.reason).toBe("newer_version");
    // A newer version may keep things this one can't check.
    expect((await problem('{"format":"calorie-diary-backup","version":3,"diary":{}}'))?.reason).toBe("newer_version");
  });

  it("names the damaged part", async () => {
    await fillDiary();
    const json = JSON.parse(await text()) as Backup;
    const damaged = (change: (copy: Backup) => void) => {
      const copy = structuredClone(json);
      change(copy);
      return problem(JSON.stringify(copy));
    };
    expect(await damaged((b) => { if (b.meals[1]) b.meals[1].localDate = "2026-02-30"; }))
      .toEqual({ reason: "damaged", message: "This backup is damaged: meal number 2 can't be read." });
    expect(await damaged((b) => { if (b.weights[0]) b.weights[0].kg = -4; }))
      .toMatchObject({ message: "This backup is damaged: weight number 1 can't be read." });
    expect(await damaged((b) => { if (b.profile) b.profile.heightCm = 9; })).toMatchObject({ reason: "damaged" });
    expect(await damaged((b) => { b.meals.push(...b.meals.slice(0, 1)); })).toMatchObject({ reason: "damaged" });
  });

  it("notices a file cut short anywhere, and unreadable photos", async () => {
    await fillDiary();
    const file = await text();
    const firstLineEnd = file.indexOf("\n");
    for (const length of [1100, firstLineEnd, firstLineEnd + 1, firstLineEnd + 500, file.length - 3]) {
      expect((await problem(file.slice(0, length)))?.reason).toBe("damaged");
    }
    expect((await problem(file.replace('"data":"', '"data":"*')))?.reason).toBe("damaged");
  });
});

describe("restoring", () => {
  it.each(["merge", "replace"] as const)("changes nothing when it fails midway (%s)", async (mode) => {
    await fillDiary();
    const backup = await read(await text());
    await clear();
    await meals.save(meal("mine", { photoId: "mine" }), photo());
    await db.targets.put(target("2026-12-10", 1500));
    const before = await everything();
    // Photos are written last, after every other table has changed.
    const failure = vi.spyOn(db.photos, "bulkPut").mockRejectedValueOnce(new Error("disk full"));
    await expect(restoreBackup(backup, mode)).rejects.toThrow("disk full");
    failure.mockRestore();
    expect(await everything()).toEqual(before);
    expect(await backupStatus.last()).toBeNull();
  });

  it("merges, keeping this device's copy on a clash and the newer version of a meal", async () => {
    await fillDiary();
    // Written without milliseconds, which sorts wrongly as text.
    await db.meals.put(meal("newer-in-file", { name: "File", updatedAt: "2026-12-25T18:00:01Z" }));
    await db.meals.put(meal("newer-here", { name: "File", updatedAt: "2026-12-25T18:00:00Z" }));
    const backup = await read(await text());
    await clear();
    await db.meals.bulkPut([
      meal("newer-in-file", { name: "Here", updatedAt: "2026-12-25T18:00:00.500Z" }),
      meal("newer-here", { name: "Here", updatedAt: "2026-12-25T18:00:00.500Z" }),
      meal("only-here"),
    ]);
    await db.targets.put(target("2026-12-20", 1700));
    // One clashes by day, the other by id after its day was changed here.
    await db.weights.bulkPut([{ id: "other", localDate: "2026-12-26", kg: 75 }, { id: "w1", localDate: "2026-12-02", kg: 81 }]);
    await profiles.save({ ...profile, heightCm: 170 });

    await restoreBackup(backup, "merge");
    expect((await db.meals.toArray()).map((m) => `${m.id}: ${m.name}`)).toEqual([
      "a: Soup", "b: Soup", "c: Soup", "newer-here: Here", "newer-in-file: File", "only-here: Soup",
    ]);
    expect((await db.targets.toArray()).map((t) => t.kcal)).toEqual([2000, 1700]);
    expect(await db.weights.orderBy("localDate").toArray()).toEqual([
      { id: "w1", localDate: "2026-12-02", kg: 81 }, { id: "other", localDate: "2026-12-26", kg: 75 },
    ]);
    expect((await profiles.get())?.heightCm).toBe(170);

    const once = await everything();
    await restoreBackup(backup, "merge");
    expect(await everything()).toEqual(once);
  });

  it("replaces the diary but keeps device settings", async () => {
    await fillDiary();
    const { file, exportedAt } = await createBackup({ includePhotos: true });
    const before = await everything();
    await clear();
    await preferences.setAccessCode("code");
    await meals.save(meal("mine", { photoId: "mine" }), photo());
    await db.weights.put({ id: "mine", localDate: "2026-12-26", kg: 60 });
    await restoreBackup(await read(file), "replace");
    expect(await everything()).toEqual(before);
    expect(await preferences.accessCode()).toBe("code");
    expect(await backupStatus.last()).toBe(exportedAt);
  });

  it("keeps photos that are still here when the file has none, and forgets them otherwise", async () => {
    await fillDiary();
    const before = await everything();
    const backup = await read(await text(false));
    expect(backup.photos).toEqual([]);
    await restoreBackup(backup, "replace");
    expect(await everything()).toEqual(before);
    await clear();
    await restoreBackup(backup, "replace");
    expect((await meals.get("a"))?.photoId).toBeUndefined();
  });

  it("removes the old photo when a newer copy of the meal has another", async () => {
    await meals.save(meal("a", { photoId: "new", updatedAt: "2026-12-26T00:00:00.000Z" }), photo());
    const backup = await read(await text());
    await clear();
    await meals.save(meal("a", { photoId: "old" }), photo());
    await restoreBackup(backup, "merge");
    expect(await db.photos.toCollection().primaryKeys()).toEqual(["new"]);
  });
});

describe("reminder", () => {
  const now = new Date("2026-12-26T17:00:00.000Z");
  const daysAgo = (days: number) => new Date(now.getTime() - days * 86_400_000).toISOString();

  it("waits 30 days from the first entry, not from the day it was logged for", async () => {
    expect(await backupStatus.reminderDue(now)).toBe(false);
    await meals.save(meal("backfilled", { localDate: "2026-01-01", createdAt: daysAgo(1) }));
    expect(await backupStatus.reminderDue(now)).toBe(false);
    await meals.save(meal("old", { createdAt: daysAgo(30) }));
    expect(await backupStatus.reminderDue(now)).toBe(true);
  });

  it("restarts after a backup or a dismissal", async () => {
    await meals.save(meal("old", { createdAt: daysAgo(90) }));
    await backupStatus.made(daysAgo(29));
    expect(await backupStatus.reminderDue(now)).toBe(false);
    await backupStatus.made(daysAgo(31));
    expect(await backupStatus.reminderDue(now)).toBe(true);
    await backupStatus.dismissReminder(now);
    expect(await backupStatus.reminderDue(now)).toBe(false);
  });
});
