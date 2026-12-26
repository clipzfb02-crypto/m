import { formatDay } from "../../domain/dates";
import { spanDays, splitSpan, type Span } from "../../domain/progress";
import { shortDay } from "./text";

/** Every weekday for a week, otherwise the first, middle and last day. */
export function dayLabels(span: Span, today: string): { x: number; text: string }[] {
  const count = spanDays(span);
  if (count === 7) {
    return splitSpan(span, "day").map(({ from }, i) => ({ x: (i + 0.5) / 7, text: formatDay(from, { weekday: "short" }) }));
  }
  return edgeLabels(splitSpan(span, "day").map(({ from }) => shortDay(from, today)));
}

export function edgeLabels(names: string[]): { x: number; text: string }[] {
  const middle = Math.floor((names.length - 1) / 2);
  const wanted = names.length < 3 ? names.map((_, i) => i) : [0, middle, names.length - 1];
  return wanted.map((i) => ({ x: (i + 0.5) / names.length, text: names[i] ?? "" }));
}
