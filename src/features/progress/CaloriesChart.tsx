import { useState } from "react";
import { averagesByPeriod, caloriePeriod, type LoggedDay, type Span } from "../../domain/progress";
import { formatWhole } from "../../domain/units";
import { dayLabels, edgeLabels } from "./axis";
import { ChartFrame, percent, PLOT_HEIGHT } from "./ChartFrame";
import { niceTicks } from "./scale";
import { periodName, plural, shortDay } from "./text";

export function CaloriesChart({ days, span }: { days: LoggedDay[]; span: Span }) {
  const [chosen, setChosen] = useState<string>();
  const period = caloriePeriod(span);
  const periods = averagesByPeriod(days, span, period);
  const bars = periods.flatMap(({ average, ...part }, i) => (average ? [{ ...part, average, x: (i + 0.5) / periods.length }] : []));
  const chosenIndex = bars.findIndex(({ from }) => from === chosen);
  const selected = chosenIndex >= 0 ? chosenIndex : bars.length - 1;

  const ticks = niceTicks(0, Math.max(...bars.flatMap(({ average }) => [average.kcal, average.target?.kcal ?? 0])), 50);
  const y = (kcal: number) => PLOT_HEIGHT * (1 - kcal / (ticks.at(-1) ?? 1));
  const barWidth = Math.min(0.64 / periods.length, 0.1);
  const targetWidth = Math.min(0.92 / periods.length, 0.14);

  return (
    <figure>
      <ChartFrame
        name="Calories chart"
        points={bars.map(({ x, average, ...part }) => ({
          x,
          title: periodName(part, period, span.to) + (period === "day" ? "" : `, ${plural(average.days, "logged day")}`),
          value:
            `${formatWhole(average.kcal)} kcal${period === "day" ? "" : " a day"}` +
            (average.target ? `, target ${formatWhole(average.target.kcal)}` : ""),
        }))}
        selected={selected}
        onSelect={(index) => setChosen(bars[index]?.from)}
        ticks={ticks}
        axisLabels={
          period === "day" ? dayLabels(span, span.to)
          : edgeLabels(periods.map((part, i) => (
              period === "week" ? shortDay(i === periods.length - 1 ? part.to : part.from, span.to) : periodName(part, period, span.to)
            )))
        }
      >
        {bars.map(({ from, x, average }) => (
          <g key={from}>
            <rect
              x={percent(x - barWidth / 2)}
              width={percent(barWidth)}
              y={y(average.kcal)}
              height={PLOT_HEIGHT - y(average.kcal)}
              rx="2"
              fill="var(--accent)"
            />
            {average.target && (
              <TargetLine x={x} width={targetWidth} y={y(average.target.kcal)} />
            )}
          </g>
        ))}
      </ChartFrame>
      <figcaption className="mt-3 text-xs text-muted">
        Bars are what you logged{period !== "day" && `, averaged over the logged days in each ${period}`}. The line across each
        bar is the target you had then.
      </figcaption>
    </figure>
  );
}

/** Outlined in the page color so it stays visible on top of a bar. */
function TargetLine({ x, width, y }: { x: number; width: number; y: number }) {
  const ends = { x1: percent(x - width / 2), x2: percent(x + width / 2), y1: y, y2: y };
  return (
    <>
      <line {...ends} stroke="var(--bg)" strokeWidth="6" />
      <line {...ends} stroke="var(--ink)" strokeWidth="2" />
    </>
  );
}
