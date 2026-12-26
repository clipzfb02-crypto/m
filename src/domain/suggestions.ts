import type { Correction } from "../../shared/estimate";
import { newId } from "./id";
import type { Meal, Slot } from "./types";

const DAY_MS = 86_400_000;
const HALF_LIFE_DAYS = 14;
const SAME_SLOT_WEIGHT = 3;
export const HISTORY_DAYS = 90;

const signature = (meal: Meal) =>
  meal.items
    .map((item) => `${item.name.trim().toLowerCase()}|${item.unit}|${Math.round(item.amount * 10)}`)
    .sort()
    .join("\n");

const daysBetween = (from: string, to: string) => Math.max(0, (Date.parse(to) - Date.parse(from)) / DAY_MS);

interface Moment {
  localDate: string;
  slot: Slot;
  /** Words to look for. While searching, meals already logged today are included. */
  query?: string;
}

/** Past meals, most likely first, for logging again with one tap. */
export function suggestMeals(history: Meal[], { localDate, slot, query = "" }: Moment, limit = 8): Meal[] {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  const groups = new Map<string, { latest: Meal; score: number; loggedNow: boolean }>();
  for (const meal of history) {
    if (meal.localDate > localDate) continue;
    const key = signature(meal);
    const score = 0.5 ** (daysBetween(meal.localDate, localDate) / HALF_LIFE_DAYS) * (meal.slot === slot ? SAME_SLOT_WEIGHT : 1);
    const loggedNow = meal.localDate === localDate && meal.slot === slot;
    const group = groups.get(key);
    if (!group) groups.set(key, { latest: meal, score, loggedNow });
    else {
      group.score += score;
      group.loggedNow ||= loggedNow;
      if (meal.loggedAt > group.latest.loggedAt) group.latest = meal;
    }
  }
  return [...groups.values()]
    .filter(({ latest, loggedNow }) => {
      if (words.length === 0) return !loggedNow;
      const names = latest.items.map((item) => item.name.toLowerCase()).join(" ");
      return words.every((word) => names.includes(word));
    })
    .sort((a, b) => b.score - a.score || b.latest.loggedAt.localeCompare(a.latest.loggedAt))
    .slice(0, limit)
    .map(({ latest }) => latest);
}

/** A fresh copy of a past meal. It has no photo, because that photo shows a different plate. */
export function repeatMeal(meal: Pick<Meal, "name" | "items">, at: { localDate: string; slot: Slot; loggedAt: string; now: string }): Meal {
  return {
    id: newId(),
    localDate: at.localDate,
    loggedAt: at.loggedAt,
    slot: at.slot,
    name: meal.name,
    // Dropping the estimate stops one correction being counted every time a meal is repeated.
    items: meal.items.map(({ estimate: _estimate, ...item }) => ({ ...item, id: newId() })),
    createdAt: at.now,
    updatedAt: at.now,
  };
}

/** The newest portion corrections, one per food, to send with the next estimate. */
export function recentCorrections(history: Meal[], limit = 10): Correction[] {
  const byName = new Map<string, Correction>();
  for (const meal of [...history].sort((a, b) => b.loggedAt.localeCompare(a.loggedAt))) {
    for (const { name, unit, amount, estimate, source } of meal.items) {
      if (!estimate || unit !== "g" || (source !== "ai_photo" && source !== "ai_text")) continue;
      const key = name.trim().toLowerCase();
      if (byName.has(key) || Math.abs(amount - estimate.amount) <= estimate.amount * 0.1) continue;
      byName.set(key, { name, estimatedGrams: estimate.amount, actualGrams: Math.min(amount, 3000) });
    }
  }
  return [...byName.values()].slice(0, limit);
}
