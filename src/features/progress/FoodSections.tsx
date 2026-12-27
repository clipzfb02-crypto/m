import type { Macro } from "../../domain/nutrition";
import { averagesOf, type Averages, type LoggedDay, type Range, type Span } from "../../domain/progress";
import { formatWhole } from "../../domain/units";
import { CaloriesChart } from "./CaloriesChart";
import { plural, RANGE_NAME } from "./text";

const MACRO_ROWS: { key: Macro; label: string; color: string }[] = [
  { key: "proteinG", label: "Protein", color: "var(--protein)" },
  { key: "carbsG", label: "Carbs", color: "var(--carbs)" },
  { key: "fatG", label: "Fat", color: "var(--fat)" },
];

function summarize({ kcal, target, days }: Averages, includesToday: boolean): string {
  const average = `${formatWhole(kcal)} kcal a day on average over ${plural(days, "logged day")}${includesToday ? " including today so far" : ""}`;
  if (!target) return `${average}.`;
  const difference = Math.round(kcal) - Math.round(target.kcal);
  const compared = difference === 0 ? "the same as" : `${formatWhole(Math.abs(difference))} ${difference < 0 ? "under" : "over"}`;
  return `${average}, ${compared} the average target of ${formatWhole(target.kcal)}.`;
}

export function FoodSections({ days, range, span }: { days: LoggedDay[]; range: Range; span: Span }) {
  const average = averagesOf(days);
  return (
    <>
      <section aria-labelledby="calories-title">
        <h2 id="calories-title" className="text-lg font-bold">Calories</h2>
        <p className="mt-1 mb-4 text-muted">
          {average
            ? summarize(average, days.at(-1)?.localDate === span.to)
            : `No food logged in ${RANGE_NAME[range]}. Days you log will show here.`}
        </p>
        {average && <CaloriesChart days={days} span={span} />}
      </section>
      {average && <MacroAverages average={average} />}
    </>
  );
}

function MacroAverages({ average }: { average: Averages }) {
  const { target, foodsMissingMacros } = average;
  return (
    <section aria-labelledby="macros-title">
      <h2 id="macros-title" className="text-lg font-bold">Average macros</h2>
      <p className="mt-1 mb-4 text-muted">Per day, over {plural(average.days, "logged day")}.</p>
      <dl className="grid gap-4">
        {MACRO_ROWS.map(({ key, label, color }) => (
          <div key={key} className="grid grid-cols-2 gap-y-1">
            <dt className="font-semibold">{label}</dt>
            <dd className="text-right tabular-nums">
              <span className="font-semibold">{formatWhole(average[key])}g</span>
              {target && <span className="text-sm text-muted"> of {formatWhole(target[key])}g</span>}
            </dd>
            {target && target[key] > 0 && (
              <dd aria-hidden="true" className="col-span-2 h-2 overflow-hidden rounded-full bg-sunken">
                <div className="h-full rounded-full" style={{ width: `${Math.min(1, average[key] / target[key]) * 100}%`, background: color }} />
              </dd>
            )}
          </div>
        ))}
      </dl>
      {foodsMissingMacros > 0 && (
        <p className="mt-4 text-sm text-muted">
          {plural(foodsMissingMacros, "food has", "foods have")} macros missing, so the real averages may be higher.
        </p>
      )}
    </section>
  );
}
