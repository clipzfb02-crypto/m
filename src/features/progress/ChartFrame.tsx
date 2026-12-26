import type { PointerEvent, ReactNode } from "react";

export const PLOT_HEIGHT = 160;
export const percent = (share: number) => `${share * 100}%`;

export interface ChartPoint {
  /** Where the point sits across the plot, from 0 to 1. */
  x: number;
  title: string;
  value: string;
}

interface Props {
  name: string;
  points: ChartPoint[];
  selected: number;
  onSelect: (index: number) => void;
  /** Lowest first and evenly spaced. The first and last are the edges of the plot. */
  ticks: number[];
  axisLabels: { x: number; text: string }[];
  /** Drawn in an SVG that is PLOT_HEIGHT tall. Use percentages across and pixels down. */
  children: ReactNode;
}

/** Axes, the selected value, and choosing a point by pointer, touch or keyboard. */
export function ChartFrame({ name, points, selected, onSelect, ticks, axisLabels, children }: Props) {
  const current = points[selected];
  const tickY = (index: number) => PLOT_HEIGHT * (1 - index / (ticks.length - 1));

  const selectNearest = (event: PointerEvent<HTMLDivElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    const x = (event.clientX - box.left) / box.width;
    const distance = (point: ChartPoint) => Math.abs(point.x - x);
    onSelect(points.reduce((best, point, i) => (distance(point) < distance(points[best] ?? point) ? i : best), 0));
  };

  return (
    <div className="rounded-lg outline-offset-4 has-focus-visible:outline-3 has-focus-visible:outline-accent">
      {current && (
        <p className="mb-4 text-sm tabular-nums">
          <span className="block text-muted">{current.title}</span>
          <span className="block font-semibold">{current.value}</span>
        </p>
      )}
      {points.length > 1 && (
        // The browser's own slider gives keyboard and screen reader control for free.
        <input
          type="range"
          className="sr-only"
          aria-label={`${name}: choose a point`}
          aria-valuetext={current && `${current.title}: ${current.value}`}
          min={0}
          max={points.length - 1}
          value={selected}
          onChange={(event) => onSelect(Number(event.target.value))}
        />
      )}
      <div className="grid grid-cols-[auto_1fr] gap-x-2 text-xs text-muted tabular-nums" aria-hidden="true">
        <div className="flex flex-col-reverse justify-between text-right leading-none" style={{ height: PLOT_HEIGHT }}>
          {ticks.map((tick) => (
            <span key={tick} className="flex h-0 items-center justify-end">{Number(tick.toFixed(1)).toLocaleString("en-US")}</span>
          ))}
        </div>
        <div
          className="cursor-pointer touch-pan-y select-none"
          onPointerDown={selectNearest}
          onPointerMove={selectNearest}
        >
          <svg width="100%" height={PLOT_HEIGHT} className="block overflow-visible">
            {ticks.map((tick, i) => (
              <line key={tick} x1="0" x2="100%" y1={tickY(i)} y2={tickY(i)} stroke="var(--line)" />
            ))}
            {current && (
              <line x1={percent(current.x)} x2={percent(current.x)} y1="-6" y2={PLOT_HEIGHT} stroke="var(--control)" />
            )}
            {children}
          </svg>
          <div className="relative mt-2 h-4 leading-4">
            {axisLabels.map(({ x, text }, i) => {
              const edge = axisLabels.length <= 3;
              const shift = edge && i === 0 ? "0" : edge && i === axisLabels.length - 1 ? "-100%" : "-50%";
              const left = shift === "0" ? 0 : shift === "-100%" ? 1 : x;
              return (
                <span key={text} className="absolute whitespace-nowrap" style={{ left: percent(left), translate: shift }}>
                  {text}
                </span>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
