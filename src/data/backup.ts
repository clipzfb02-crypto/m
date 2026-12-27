import { z } from "zod";
import { toLocalDate } from "../domain/dates";
import type { Meal } from "../domain/types";
import { contentsSchema, encodePhoto, firstLine, FORMAT, lastLine, parseFile, VERSION, type Contents } from "./backupFormat";
import { db, type PhotoRow } from "./db";
import { profiles } from "./repositories";

const DAY_MS = 86_400_000;
const REMIND_AFTER_DAYS = 30;

export interface Backup extends Contents {
  photos: PhotoRow[];
}

export interface BackupSummary {
  exportedAt: string;
  meals: number;
  weights: number;
  water: number;
  savedMeals: number;
  photos: number;
  /** First and last day with a meal, weight or water, if there are any. */
  days: { from: string; to: string } | null;
}

export type ReadResult =
  | { ok: true; backup: Backup; summary: BackupSummary }
  | { ok: false; reason: "not_a_backup" | "newer_version" | "damaged" | "unreadable"; message: string };

/**
 * Everything the user entered, as one file. The access code, AI consent and
 * unfinished setup answers are left out on purpose.
 */
export async function createBackup({ includePhotos }: { includePhotos: boolean }) {
  const now = new Date();
  const contents = await db.transaction("r", [db.meals, db.targets, db.weights, db.water, db.savedMeals, db.settings], async () => ({
    format: FORMAT,
    version: VERSION,
    exportedAt: now.toISOString(),
    meals: await db.meals.toArray(),
    targets: await db.targets.toArray(),
    weights: await db.weights.toArray(),
    water: await db.water.toArray(),
    savedMeals: await db.savedMeals.toArray(),
    profile: await profiles.get(),
  }));
  // Checked here too, so the app never hands out a file it would later refuse.
  const parts: BlobPart[] = [firstLine(contentsSchema.parse(contents))];

  let missingPhotos = 0;
  if (includePhotos) {
    const ids = contents.meals.flatMap((meal) => meal.photoId ?? []);
    for (const id of new Set(ids)) {
      try {
        const photo = await db.photos.get(id);
        if (!photo) continue;
        const line = await encodePhoto(id, photo.blob);
        // As a Blob, the browser can move the text out of memory.
        parts.push(new Blob([parts.length > 1 ? ",\n" : "", line]));
      } catch {
        missingPhotos += 1;
      }
    }
  }
  parts.push(parts.length > 1 ? `\n${lastLine}` : lastLine);
  return {
    file: new Blob(parts, { type: "application/json" }),
    name: `calorie-diary-${toLocalDate(now)}.json`,
    exportedAt: contents.exportedAt,
    /** Photos the browser could not read back. The rest of the file is complete. */
    missingPhotos,
  };
}

const PART_NAMES: Record<string, string> = {
  meals: "meal",
  targets: "daily target",
  weights: "weight",
  water: "water entry",
  savedMeals: "saved meal",
};

function describeDamage(error: unknown): string {
  const path = error instanceof z.ZodError ? (error.issues[0]?.path ?? []) : [];
  const [table, row] = path;
  if (table === "profile") return "This backup is damaged: your profile can't be read.";
  const name = PART_NAMES[String(table)];
  if (name && typeof row === "number") return `This backup is damaged: ${name} number ${row + 1} can't be read.`;
  return "This backup is damaged or incomplete.";
}

/** Checks a whole file without touching the diary. */
export async function readBackup(file: Blob): Promise<ReadResult> {
  try {
    const start = await file.slice(0, 1024).text();
    if (!/^\s*\{/.test(start) || !start.includes(`"${FORMAT}"`)) {
      return { ok: false, reason: "not_a_backup", message: "This file isn't a backup from this app." };
    }
    const { contents, photos } = await parseFile(file, isNewer);
    if (isNewer(contents)) {
      return {
        ok: false,
        reason: "newer_version",
        message: "This backup was made by a newer version of the app. Update the app, then try again.",
      };
    }
    const backup = { ...contentsSchema.parse(contents), photos };
    return { ok: true, backup, summary: summarize(backup) };
  } catch (error) {
    if (error instanceof DOMException && error.name !== "InvalidCharacterError") {
      return { ok: false, reason: "unreadable", message: "This file couldn't be opened. Check it is still on your device." };
    }
    return { ok: false, reason: "damaged", message: describeDamage(error) };
  }
}

const isNewer = (contents: unknown) =>
  (z.object({ version: z.number() }).safeParse(contents).data?.version ?? VERSION) > VERSION;

function summarize(backup: Backup): BackupSummary {
  const days = [...backup.meals, ...backup.weights, ...backup.water].map((row) => row.localDate).sort();
  const from = days[0];
  const to = days.at(-1);
  return {
    exportedAt: backup.exportedAt,
    meals: backup.meals.length,
    weights: backup.weights.length,
    water: backup.water.length,
    savedMeals: backup.savedMeals.length,
    photos: backup.photos.length,
    days: from && to ? { from, to } : null,
  };
}

export type RestoreMode = "merge" | "replace";

/** Puts a checked backup into the diary. If any part fails, nothing changes. */
export async function restoreBackup(backup: Backup, mode: RestoreMode): Promise<void> {
  const tables = [db.meals, db.targets, db.weights, db.water, db.savedMeals, db.photos, db.settings];
  await db.transaction("rw", tables, async () => {
    if (mode === "replace") {
      await Promise.all([db.meals, db.targets, db.weights, db.water, db.savedMeals].map((table) => table.clear()));
      await db.settings.delete("profile");
      // The diary now matches this file, so it counts as the last backup.
      await db.settings.put({ key: LAST_BACKUP, value: backup.exportedAt });
    }
    const replaced = await addMeals(backup);
    await db.targets.bulkPut(await missingFrom(db.targets, backup.targets, (target) => target.effectiveFrom));
    const weights = await missingFrom(db.weights, backup.weights, (weight) => weight.id);
    const weighedDays = new Set(await db.weights.orderBy("localDate").uniqueKeys());
    await db.weights.bulkAdd(weights.filter((weight) => !weighedDays.has(weight.localDate)));
    await db.water.bulkAdd(await missingFrom(db.water, backup.water, (entry) => entry.id));
    await db.savedMeals.bulkAdd(await missingFrom(db.savedMeals, backup.savedMeals, (saved) => saved.id));
    if (backup.profile && !(await profiles.get())) await profiles.save(backup.profile);
    await matchPhotos(backup, mode === "replace" ? "all" : replaced);
  });
}

/** Adds meals that are new or newer than the copy here. Returns photo ids of the copies written over. */
async function addMeals(backup: Backup): Promise<string[]> {
  const here = await db.meals.bulkGet(backup.meals.map((meal) => meal.id));
  const isNewerMeal = (meal: Meal, current: Meal | undefined) =>
    !current || Date.parse(meal.updatedAt) > Date.parse(current.updatedAt);
  const incoming = backup.meals.filter((meal, i) => isNewerMeal(meal, here[i]));
  const written = new Set(incoming.map((meal) => meal.id));
  await db.meals.bulkPut(incoming);
  return here.flatMap((meal) => (meal?.photoId && written.has(meal.id) ? [meal.photoId] : []));
}

/** Rows whose key is not in the table yet. */
async function missingFrom<T>(table: { bulkGet: (keys: string[]) => PromiseLike<(T | undefined)[]> }, rows: T[], key: (row: T) => string) {
  const here = await table.bulkGet(rows.map(key));
  return rows.filter((_, i) => here[i] === undefined);
}

/** Adds photos the meals need, removes ones they no longer use, and forgets ones that exist nowhere. */
async function matchPhotos(backup: Backup, maybeUnused: string[] | "all"): Promise<void> {
  const withPhotos = await db.meals.filter((meal) => meal.photoId !== undefined).toArray();
  const needed = new Set(withPhotos.map((meal) => meal.photoId));
  const here = new Set(await db.photos.toCollection().primaryKeys());
  const added = backup.photos.filter((photo) => needed.has(photo.id) && !here.has(photo.id));
  await db.photos.bulkPut(added);

  const candidates = maybeUnused === "all" ? [...here] : maybeUnused;
  await db.photos.bulkDelete(candidates.filter((id) => !needed.has(id)));

  for (const photo of added) here.add(photo.id);
  const restored = new Set(backup.meals.map((meal) => meal.id));
  await db.meals.bulkPut(
    withPhotos
      .filter((meal) => restored.has(meal.id) && meal.photoId && !here.has(meal.photoId))
      .map(({ photoId: _photoId, ...meal }) => meal),
  );
}

/** Removes everything this app has stored in the browser. */
export async function deleteEverything(): Promise<void> {
  await db.transaction("rw", db.tables, () => Promise.all(db.tables.map((table) => table.clear())));
  // By name, because on GitHub Pages other sites of the same owner share this storage.
  for (const key of ["theme", "askedToKeepStorage"]) localStorage.removeItem(key);
  // Missing on plain http.
  if ("caches" in globalThis) await Promise.all((await caches.keys()).filter((name) => name.startsWith("app-")).map((name) => caches.delete(name)));
}

const LAST_BACKUP = "lastBackup";
const REMINDER_DISMISSED = "backupReminderDismissed";

async function timeOf(key: string): Promise<string | null> {
  return z.iso.datetime().safeParse((await db.settings.get(key))?.value).data ?? null;
}

export const backupStatus = {
  /** When the last backup was made, or null if there has never been one. */
  last: () => timeOf(LAST_BACKUP),
  made: (at: string) => db.settings.put({ key: LAST_BACKUP, value: at }),
  /** Hides the reminder until another 30 days have passed. */
  dismissReminder: (now: Date) => db.settings.put({ key: REMINDER_DISMISSED, value: now.toISOString() }),
  /** True when the diary has meals and 30 days have passed since the last backup, or since the first meal. */
  reminderDue: async (now: Date): Promise<boolean> => {
    const cutoff = now.getTime() - REMIND_AFTER_DAYS * DAY_MS;
    const isRecent = (time: string | null) => time !== null && Date.parse(time) > cutoff;
    const last = await backupStatus.last();
    if (isRecent(last) || isRecent(await timeOf(REMINDER_DISMISSED))) return false;
    if (last) return (await db.meals.count()) > 0;
    const old = await db.meals.orderBy("localDate").filter((meal) => !isRecent(meal.createdAt)).first();
    return old !== undefined;
  },
};
