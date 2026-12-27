import { useRef, useState } from "react";
import { weightLog } from "../../data/tracking";
import { relativeDay } from "../../domain/dates";
import { weightSeries, type Range, type Span, type WeightPoint } from "../../domain/progress";
import type { Units, WeightEntry } from "../../domain/types";
import { formatWeight, kgToLb, toInput } from "../../domain/units";
import { Button } from "../../ui/button";
import { useToast } from "../../ui/toast";
import { RANGE_NAME, shortDay } from "./text";
import { WeightChart } from "./WeightChart";
import { WeightDialog } from "./WeightDialog";

const ROWS_AT_FIRST = 3;

function summarize(points: WeightPoint[], all: WeightEntry[], range: Range, span: Span, units: Units): string {
  // A number never ends up on a different line from its unit.
  const showWeight = (kg: number) => formatWeight(kg, units).replace(" ", "\u00a0");
  const first = points[0];
  const last = points.at(-1);
  if (!first || !last) {
    const latest = all.findLast(({ localDate }) => localDate <= span.to);
    return latest
      ? `No weights in ${RANGE_NAME[range]}. The last one was ${showWeight(latest.kg)} on ${shortDay(latest.localDate, span.to)}.`
      : "Weights you add will show here with a 7-day average.";
  }
  if (first === last) return `One weight in ${RANGE_NAME[range]}: ${showWeight(last.kg)} on ${shortDay(last.localDate, span.to)}.`;
  // Work from the rounded numbers on screen so the difference always matches them.
  const rounded = (kg: number) => Number(toInput(units === "metric" ? kg : kgToLb(kg)));
  const change = rounded(last.averageKg) - rounded(first.averageKg);
  const since = shortDay(first.localDate, span.to);
  const size = `${toInput(Math.abs(change))}\u00a0${units === "metric" ? "kg" : "lb"}`;
  const now = `Your 7-day average was ${showWeight(last.averageKg)} on ${shortDay(last.localDate, span.to)}`;
  return toInput(Math.abs(change)) === "0" ? `${now}, the same as on ${since}.` : `${now}, ${size} ${change < 0 ? "lower" : "higher"} than on ${since}.`;
}

interface Props {
  all: WeightEntry[];
  range: Range;
  span: Span;
  units: Units;
}

export function WeightSection({ all, range, span, units }: Props) {
  const showToast = useToast();
  const heading = useRef<HTMLHeadingElement>(null);
  const [open, setOpen] = useState<WeightEntry | "new" | null>(null);
  const [showAll, setShowAll] = useState(false);
  const today = span.to;
  const points = weightSeries(all, span);
  const newestFirst = points.toReversed();
  const rows = showAll ? newestFirst : newestFirst.slice(0, ROWS_AT_FIRST);

  const remove = async ({ id, localDate, kg }: WeightEntry) => {
    // The row that had focus is about to go.
    heading.current?.focus();
    try {
      await weightLog.remove(id);
    } catch {
      showToast({ message: "That weight couldn't be deleted." });
      return;
    }
    const undo = () => {
      weightLog.save({ id, localDate, kg }).catch(() => showToast({ message: "That weight couldn't be put back." }));
    };
    showToast({ message: "Weight deleted", action: { label: "Undo", run: undo } });
  };

  return (
    <section aria-labelledby="weight-title">
      <h2 ref={heading} tabIndex={-1} id="weight-title" className="text-lg font-bold">Weight</h2>
      <p className="mt-1 mb-4 text-muted">{summarize(points, all, range, span, units)}</p>
      {points.length > 1 && <WeightChart points={points} span={span} units={units} />}
      {rows.length > 0 && (
        <ul aria-label="Weigh-ins" className="mt-4 divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface">
          {rows.map((point) => (
            <li key={point.id}>
              <button
                type="button"
                className="flex min-h-12 w-full items-center justify-between gap-4 px-4 py-2 text-left -outline-offset-3 hover:bg-sunken"
                onClick={() => setOpen(all.find(({ id }) => id === point.id) ?? null)}
              >
                <span>
                  {relativeDay(point.localDate, today)}
                  {point.localDate.slice(0, 4) !== today.slice(0, 4) && `, ${point.localDate.slice(0, 4)}`}
                </span>
                <span className="flex items-baseline gap-3">
                  <span className="font-semibold tabular-nums">{formatWeight(point.kg, units)}</span>
                  <span className="text-sm font-medium text-accent">Edit</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {newestFirst.length > ROWS_AT_FIRST && (
        <Button variant="quiet" className="mt-2 w-full" aria-expanded={showAll} onClick={() => setShowAll(!showAll)}>
          {showAll ? "Show fewer weigh-ins" : `Show all ${newestFirst.length} weigh-ins`}
        </Button>
      )}
      <Button className="mt-3 w-full" onClick={() => setOpen("new")}>Add weight</Button>
      {open && (
        <WeightDialog
          {...(open !== "new" && { entry: open })}
          all={all}
          units={units}
          today={today}
          onDelete={(entry) => void remove(entry)}
          onClose={() => setOpen(null)}
        />
      )}
    </section>
  );
}
