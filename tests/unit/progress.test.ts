import { describe, expect, it } from "vitest";
import { addDays } from "../../src/domain/dates";
import { manualItem } from "../../src/domain/nutrition";
import {
  averagesByPeriod, averagesOf, caloriePeriod, daysBetween, loggedDays, loggingStreak, spanDays, spanFor, splitSpan,
  thinWeights, weightSeries,
} from "../../src/domain/progress";
import type { Meal, Nutrients, Targets, WeightEntry } from "../../src/domain/types";
import { niceTicks } from "../../src/features/progress/scale";

const today = "2026-12-26";
const weight = (localDate: string, kg: number): WeightEntry => ({ id: localDate, localDate, kg });
const meal = (localDate: string, ...foods: Nutrients[]): Meal => {
  const at = `${localDate}T12:00:00.000Z`;
  return {
    id: `${localDate}-${foods[0]?.kcal}`, localDate, slot: "lunch", name: "Soup", loggedAt: at, createdAt: at, updatedAt: at,
    items: foods.map((food, i) => manualItem({ id: String(i), name: "Soup", unit: "serving", amount: 1 }, food)),
  };
};
const plan = (effectiveFrom: string, kcal: number): Targets => ({
  effectiveFrom, kcal, proteinG: 100, carbsG: 200, fatG: 60, isCustom: false,
});
const full = (kcal: number): Nutrients => ({ kcal, proteinG: 10, carbsG: 20, fatG: 5 });

describe("ranges", () => {
  it("end today and include it", () => {
    expect(spanFor("7", today)).toEqual({ from: "2026-12-20", to: today });
    expect(spanDays(spanFor("30", today))).toBe(30);
    expect(spanDays(spanFor("90", today))).toBe(90);
  });

  it("start all time on the first record, or today when there is none", () => {
    expect(spanFor("all", today, "2025-03-01")).toEqual({ from: "2025-03-01", to: today });
    expect(spanFor("all", today)).toEqual({ from: today, to: today });
    expect(spanFor("all", today, "2026-12-27")).toEqual({ from: today, to: today });
  });

  it("count days across both clock changes", () => {
    expect(daysBetween("2026-03-07", "2026-03-09")).toBe(2);
    expect(daysBetween("2026-10-31", "2026-11-02")).toBe(2);
    expect(splitSpan(spanFor("7", "2026-11-03"), "day").map(({ from }) => from)).toEqual([
      "2026-10-28", "2026-10-29", "2026-10-30", "2026-10-31", "2026-11-01", "2026-11-02", "2026-11-03",
    ]);
  });

  it.each(["day", "week", "month", "year"] as const)("split by %s without gaps or overlaps", (period) => {
    const span = { from: "2025-02-10", to: today };
    const parts = splitSpan(span, period);
    expect(parts[0]?.from).toBe(span.from);
    expect(parts.at(-1)?.to).toBe(span.to);
    for (const [i, part] of parts.entries()) {
      expect(part.from <= part.to).toBe(true);
      if (i > 0) expect(part.from).toBe(addDays(parts[i - 1]?.to ?? "", 1));
    }
  });

  it("stay readable however long the history is", () => {
    for (const days of [1, 7, 30, 90, 183, 400, 1400, 1500, 7000]) {
      const span = { from: addDays(today, 1 - days), to: today };
      expect(splitSpan(span, caloriePeriod(span)).length).toBeLessThanOrEqual(50);
    }
  });
});

describe("weight series", () => {
  it("averages only the weights that exist in the last 7 calendar days", () => {
    const points = weightSeries([weight("2026-12-26", 82), weight("2026-12-20", 80), weight("2026-12-19", 70)], spanFor("7", today));
    expect(points.map(({ localDate, averageKg }) => [localDate, averageKg])).toEqual([["2026-12-20", 75], ["2026-12-26", 81]]);
  });

  it("covers 7 days across a clock change", () => {
    for (const day of ["2026-03-10", "2026-11-03"]) {
      const points = weightSeries([weight(addDays(day, -7), 100), weight(addDays(day, -6), 80), weight(day, 82)], spanFor("30", day));
      expect(points.at(-1)?.averageKg).toBe(81);
    }
  });

  it("marks gaps longer than a week and adds no points in them", () => {
    const points = weightSeries([weight("2026-12-01", 80), weight("2026-12-08", 79), weight("2026-12-16", 78)], spanFor("30", today));
    expect(points.map(({ afterGap, averageKg }) => [afterGap, averageKg])).toEqual([[false, 80], [false, 79], [true, 78]]);
  });

  it("handles one entry, none, and entries after today", () => {
    expect(weightSeries([weight(today, 80)], spanFor("7", today))).toMatchObject([{ kg: 80, averageKg: 80, afterGap: false }]);
    expect(weightSeries([], spanFor("7", today))).toEqual([]);
    expect(weightSeries([weight("2026-12-27", 80)], spanFor("7", today))).toEqual([]);
  });

  it("thins to the last weigh-in of each period and remembers gaps", () => {
    const span = { from: "2026-12-06", to: today };
    const points = weightSeries([weight("2026-11-20", 81), weight("2026-12-07", 80), weight("2026-12-12", 79), weight(today, 78)], span);
    expect(thinWeights(points, span, "week").map(({ localDate, afterGap }) => [localDate, afterGap])).toEqual([
      ["2026-12-12", true], [today, true],
    ]);
    expect(thinWeights(points, span, "day")).toEqual(points);
  });
});

describe("averages", () => {
  const span = spanFor("7", today);

  it("use logged days only, and the targets each day had", () => {
    const meals = [meal(today, full(500)), meal(today, full(1000)), meal("2026-12-22", full(2500)), meal("2026-12-19", full(9000))];
    const days = loggedDays(meals, [plan("2026-12-24", 1800), plan("2026-01-01", 2200)], span);
    expect(days.map(({ localDate, totals, target }) => [localDate, totals.kcal, target?.kcal])).toEqual([
      ["2026-12-22", 2500, 2200], [today, 1500, 1800],
    ]);
    expect(averagesOf(days)).toMatchObject({ days: 2, kcal: 2000, proteinG: 15, foodsMissingMacros: 0, target: { kcal: 2000 } });
  });

  it("count foods without macros", () => {
    const days = loggedDays([meal(today, full(100), { kcal: 50 }), meal("2026-12-25", { kcal: 70, proteinG: 3 })], [], span);
    expect(averagesOf(days)).toMatchObject({ foodsMissingMacros: 2, target: undefined });
  });

  it("are null with no logged days", () => {
    expect(averagesOf(loggedDays([], [plan(today, 2000)], span))).toBeNull();
  });

  it("group by period and leave empty periods empty", () => {
    const month = { from: "2026-12-06", to: today };
    const days = loggedDays([meal(today, full(1000)), meal("2026-12-20", full(2000)), meal("2026-12-06", full(1500))], [], month);
    expect(averagesByPeriod(days, month, "week").map(({ from, average }) => [from, average?.kcal, average?.days])).toEqual([
      ["2026-12-06", 1500, 1], ["2026-12-13", undefined, undefined], ["2026-12-20", 1500, 2],
    ]);
  });
});

describe("logging streak", () => {
  it("counts back from today, or from yesterday while today is empty", () => {
    expect(loggingStreak(["2026-12-24", "2026-12-25", today], today)).toEqual({ days: 3, includesToday: true });
    expect(loggingStreak(["2026-12-24", "2026-12-25"], today)).toEqual({ days: 2, includesToday: false });
  });

  it("stops at a gap", () => {
    expect(loggingStreak(["2026-12-23", "2026-12-25", today], today).days).toBe(2);
    expect(loggingStreak(["2026-12-24"], today).days).toBe(0);
    expect(loggingStreak([], today).days).toBe(0);
  });

  it("runs through clock changes", () => {
    for (const day of ["2026-03-10", "2026-11-03"]) {
      const logged = Array.from({ length: 5 }, (_, i) => addDays(day, -i));
      expect(loggingStreak(logged, day).days).toBe(5);
    }
  });
});

describe("chart ticks", () => {
  it("are round numbers that cover the values", () => {
    expect(niceTicks(0, 2300, 50)).toEqual([0, 1000, 2000, 3000]);
    expect(niceTicks(79.6, 80.4, 1)).toEqual([79, 80, 81]);
    expect(niceTicks(80, 80, 1)).toEqual([80, 81]);
    expect(niceTicks(0, 0, 50)).toEqual([0, 50]);
  });
});
