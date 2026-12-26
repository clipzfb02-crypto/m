import { useState } from "react";
import { daysBetween, spanDays, thinWeights, weightPeriod, type Span, type WeightPoint } from "../../domain/progress";
import type { Units } from "../../domain/types";
import { formatWeight, kgToLb } from "../../domain/units";
import { dayLabels } from "./axis";
import { ChartFrame, percent, PLOT_HEIGHT } from "./ChartFrame";
import { niceTicks } from "./scale";
import { periodName } from "./text";

interface Props {
  points: WeightPoint[];
  span: Span;
  units: Units;
}

export function WeightChart({ points, span, units }: Props) {
  const [chosen, setChosen] = useState<string>();
  const period = weightPeriod(span);
  const shown = thinWeights(points, span, period);
  const chosenIndex = shown.findIndex(({ localDate }) => localDate === chosen);
  const selected = chosenIndex >= 0 ? chosenIndex : shown.length - 1;

  const inUnits = (kg: number) => (units === "metric" ? kg : kgToLb(kg));
  const values = shown.flatMap(({ kg, averageKg }) => [inUnits(kg), inUnits(averageKg)]);
  const ticks = niceTicks(Math.min(...values), Math.max(...values), 1);
  const [low = 0] = ticks;
  const high = ticks.at(-1) ?? 1;
  const y = (kg: number) => PLOT_HEIGHT * (1 - (inUnits(kg) - low) / (high - low));
  const x = (localDate: string) => (daysBetween(span.from, localDate) + 0.5) / spanDays(span);
  const hasGap = shown.some(({ afterGap }, i) => i > 0 && afterGap);

  return (
    <figure>
      <ChartFrame
        name="Weight chart"
        points={shown.map(({ localDate, kg, averageKg }) => ({
          x: x(localDate),
          title: periodName({ from: localDate, to: localDate }, "day", span.to),
          value: `${formatWeight(kg, units)}, average ${formatWeight(averageKg, units)}`,
        }))}
        selected={selected}
        onSelect={(index) => setChosen(shown[index]?.localDate)}
        ticks={ticks}
        axisLabels={dayLabels(span, span.to)}
      >
        {shown.map(({ id, localDate, kg }, i) => (
          <circle
            key={id}
            cx={percent(x(localDate))}
            cy={y(kg)}
            r={i === selected ? 5 : shown.length > 40 ? 2 : 3}
            fill={i === selected ? "var(--ink)" : "var(--control)"}
          />
        ))}
        {shown.map(({ id, localDate, averageKg, afterGap }, i) => {
          const before = shown[i - 1];
          return (
            before && (
              <line
                key={id}
                x1={percent(x(before.localDate))}
                y1={y(before.averageKg)}
                x2={percent(x(localDate))}
                y2={y(averageKg)}
                stroke="var(--accent)"
                strokeWidth="2.5"
                strokeLinecap="round"
                strokeDasharray={afterGap ? "2 6" : undefined}
              />
            )
          );
        })}
      </ChartFrame>
      <figcaption className="mt-3 text-xs text-muted">
        Dots are weigh-ins. The line is the 7-day average{hasGap && ", dotted where weigh-ins are more than a week apart"}.
        {period !== "day" && ` Shows the last weigh-in of each ${period}.`}
      </figcaption>
    </figure>
  );
}
