import type { Macro, Totals } from "../../domain/nutrition";
import type { Targets } from "../../domain/types";
import { formatWhole } from "../../domain/units";
import { Ring } from "../../ui/Ring";

const MACRO_RINGS: { key: Macro; label: string; color: string }[] = [
  { key: "proteinG", label: "Protein", color: "var(--protein)" },
  { key: "carbsG", label: "Carbs", color: "var(--carbs)" },
  { key: "fatG", label: "Fat", color: "var(--fat)" },
];

// Work from the rounded numbers on screen so eaten + left always equals the target.
const remaining = (target: number, eaten: number) => Math.round(target) - Math.round(eaten);

export function DaySummary({ totals, targets }: { totals: Totals; targets: Targets }) {
  const left = remaining(targets.kcal, totals.kcal);
  return (
    <section aria-label="Day summary">
      <Ring value={totals.kcal} target={targets.kcal} stroke={7} color={left < 0 ? "var(--muted)" : "var(--accent)"} className="mx-auto w-48">
        <p>
          <span className="block text-5xl leading-none font-bold tracking-tighter tabular-nums">{formatWhole(Math.abs(left))}</span>
          <span className="mt-1 block font-medium">{left < 0 ? "calories over" : "calories left"}</span>
        </p>
      </Ring>
      <p className="mt-2 text-center text-sm text-muted tabular-nums">
        {formatWhole(totals.kcal)} eaten of {formatWhole(targets.kcal)}
      </p>

      <dl className="mt-4 grid grid-cols-3 gap-2">
        {MACRO_RINGS.map(({ key, label, color }) => {
          const macroLeft = remaining(targets[key], totals[key]);
          return (
            <div key={key} className="flex flex-col items-center">
              <dt className="order-2 mt-1 text-sm font-semibold">{label}</dt>
              <dd className="order-1 w-20">
                <Ring value={totals[key]} target={targets[key]} stroke={9} color={macroLeft < 0 ? "var(--muted)" : color}>
                  <span className="font-bold tabular-nums">{formatWhole(Math.abs(macroLeft))}g</span>
                  <span className="block text-xs leading-tight">{macroLeft < 0 ? "over" : "left"}</span>
                </Ring>
              </dd>
              <dd className="order-3 text-xs text-muted tabular-nums">
                {formatWhole(totals[key])} of {formatWhole(targets[key])}g
              </dd>
            </div>
          );
        })}
      </dl>
      {totals.foodsMissingMacros > 0 && (
        <p className="mt-4 text-center text-sm text-muted">
          {totals.foodsMissingMacros === 1 ? "1 food has" : `${totals.foodsMissingMacros} foods have`} macros missing, so
          the real macro totals may be higher.
        </p>
      )}
    </section>
  );
}
