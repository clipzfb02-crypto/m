import { addDays } from "./dates";
import { targetsFor, totalOfMeals, type Totals } from "./nutrition";
import type { Meal, Targets, TargetValues, WeightEntry } from "./types";

export const RANGES = ["7", "30", "90", "all"] as const;
export type Range = (typeof RANGES)[number];

/** Both days are included. */
export interface Span {
  from: string;
  to: string;
}

/** Every range ends today. "All" starts on the first day that has anything recorded. */
export function spanFor(range: Range, today: string, firstDay?: string): Span {
  if (range !== "all") return { from: addDays(today, 1 - Number(range)), to: today };
  return { from: firstDay && firstDay < today ? firstDay : today, to: today };
}

const inSpan = (localDate: string, { from, to }: Span) => localDate >= from && localDate <= to;
const dayNumber = (localDate: string) => Date.parse(`${localDate}T00:00:00Z`) / 86_400_000;
const mean = (values: number[]) => values.reduce((sum, value) => sum + value, 0) / values.length;

export const daysBetween = (from: string, to: string) => Math.round(dayNumber(to) - dayNumber(from));
export const spanDays = ({ from, to }: Span) => daysBetween(from, to) + 1;

export type Period = "day" | "week" | "month" | "year";

/** Splits a span into periods. Weeks are counted back from the last day; months and years follow the calendar. */
export function splitSpan({ from, to }: Span, period: Period): Span[] {
  const parts: Span[] = [];
  for (let end = to; end >= from; ) {
    const start =
      period === "day" ? end
      : period === "week" ? addDays(end, -6)
      : period === "month" ? `${end.slice(0, 7)}-01`
      : `${end.slice(0, 4)}-01-01`;
    parts.unshift({ from: start < from ? from : start, to: end });
    end = addDays(start, -1);
  }
  return parts;
}

export interface WeightPoint {
  id: string;
  localDate: string;
  kg: number;
  /** Mean of the weights that exist on this day and the 6 days before it. */
  averageKg: number;
  /** More than a week passed without a weight at some point since the previous point. */
  afterGap: boolean;
}

/** Weights in the span, oldest first. Earlier weights still count towards the first averages. */
export function weightSeries(entries: WeightEntry[], span: Span): WeightPoint[] {
  const sorted = [...entries].sort((a, b) => a.localDate.localeCompare(b.localDate));
  let windowStart = 0;
  return sorted
    .map((entry, i) => {
      const earliest = addDays(entry.localDate, -6);
      while ((sorted[windowStart]?.localDate ?? earliest) < earliest) windowStart += 1;
      const previous = sorted[i - 1];
      return {
        ...entry,
        averageKg: mean(sorted.slice(windowStart, i + 1).map(({ kg }) => kg)),
        afterGap: previous !== undefined && daysBetween(previous.localDate, entry.localDate) > 7,
      };
    })
    .filter(({ localDate }) => inSpan(localDate, span));
}

/** Keeps the last real weigh-in of each period, so a long history stays readable. */
export function thinWeights(points: WeightPoint[], span: Span, period: Period): WeightPoint[] {
  if (period === "day") return points;
  return splitSpan(span, period).flatMap((part) => {
    const inside = points.filter(({ localDate }) => inSpan(localDate, part));
    const last = inside.at(-1);
    return last ? [{ ...last, afterGap: inside.some((point) => point.afterGap) }] : [];
  });
}

export interface LoggedDay {
  localDate: string;
  totals: Totals;
  /** The targets in force on that day. */
  target: Targets | undefined;
}

/** One entry for each day with food, oldest first. Days without food are left out, never counted as zero. */
export function loggedDays(meals: Meal[], targets: Targets[], span: Span): LoggedDay[] {
  const byDay = new Map<string, Meal[]>();
  for (const meal of meals) {
    if (!inSpan(meal.localDate, span)) continue;
    const sameDay = byDay.get(meal.localDate);
    if (sameDay) sameDay.push(meal);
    else byDay.set(meal.localDate, [meal]);
  }
  return [...byDay]
    .sort(([a], [b]) => a.localeCompare(b))
    .map(([localDate, eaten]) => ({
      localDate,
      totals: totalOfMeals(eaten),
      target: targetsFor(targets, localDate),
    }));
}

export interface Averages extends TargetValues {
  /** How many logged days the averages are based on. */
  days: number;
  /** Foods with no value for at least one macro, so the real macro averages may be higher. */
  foodsMissingMacros: number;
  target: TargetValues | undefined;
}

const meanValues = (all: TargetValues[]): TargetValues => ({
  kcal: mean(all.map(({ kcal }) => kcal)),
  proteinG: mean(all.map(({ proteinG }) => proteinG)),
  carbsG: mean(all.map(({ carbsG }) => carbsG)),
  fatG: mean(all.map(({ fatG }) => fatG)),
});

export function averagesOf(days: LoggedDay[]): Averages | null {
  if (days.length === 0) return null;
  const targets = days.flatMap(({ target }) => target ?? []);
  return {
    ...meanValues(days.map(({ totals }) => totals)),
    days: days.length,
    foodsMissingMacros: days.reduce((sum, { totals }) => sum + totals.foodsMissingMacros, 0),
    target: targets.length > 0 ? meanValues(targets) : undefined,
  };
}

export interface PeriodAverage extends Span {
  /** Null when nothing was logged in the period. */
  average: Averages | null;
}

export function averagesByPeriod(days: LoggedDay[], span: Span, period: Period): PeriodAverage[] {
  return splitSpan(span, period).map((part) => ({
    ...part,
    average: averagesOf(days.filter(({ localDate }) => inSpan(localDate, part))),
  }));
}

/** Few enough bars to read on a small phone. */
export function caloriePeriod(span: Span): Period {
  const days = spanDays(span);
  if (days <= 31) return "day";
  if (days <= 182) return "week";
  return days <= 4 * 366 ? "month" : "year";
}

export function weightPeriod(span: Span): Period {
  const days = spanDays(span);
  if (days <= 92) return "day";
  return days <= 2 * 366 ? "week" : "month";
}

/** Days in a row with food logged. A day still in progress doesn't end the streak. */
export function loggingStreak(logged: Iterable<string>, today: string): { days: number; includesToday: boolean } {
  const all = new Set(logged);
  const includesToday = all.has(today);
  let days = 0;
  for (let day = includesToday ? today : addDays(today, -1); all.has(day); day = addDays(day, -1)) days += 1;
  return { days, includesToday };
}
