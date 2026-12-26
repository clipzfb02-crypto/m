import { formatDay } from "../../domain/dates";
import type { Period, Range, Span } from "../../domain/progress";

export const RANGE_NAME: Record<Range, string> = {
  "7": "the last 7 days",
  "30": "the last 30 days",
  "90": "the last 90 days",
  all: "your whole history",
};

export const plural = (count: number, one: string, many = `${one}s`) => `${count} ${count === 1 ? one : many}`;

/** "Dec 24", with the year when it isn't this one. */
export const shortDay = (localDate: string, today: string) =>
  formatDay(localDate, {
    month: "short",
    day: "numeric",
    ...(localDate.slice(0, 4) !== today.slice(0, 4) && { year: "numeric" }),
  });

export function periodName({ from, to }: Span, period: Period, today: string): string {
  if (period === "day") return `${formatDay(from, { weekday: "short" })}, ${shortDay(from, today)}`;
  if (period === "week") return from === to ? shortDay(from, today) : `${shortDay(from, today)} to ${shortDay(to, today)}`;
  return formatDay(from, period === "month" ? { month: "short", year: "numeric" } : { year: "numeric" });
}
