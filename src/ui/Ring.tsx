import type { ReactNode } from "react";

interface RingProps {
  value: number;
  target: number;
  stroke: number;
  /** A CSS colour, normally one of the theme variables. */
  color: string;
  children: ReactNode;
  className?: string;
}

/** Decorative progress ring. The text beside or inside it carries the meaning. */
export function Ring({ value, target, stroke, color, children, className = "" }: RingProps) {
  const radius = 50 - stroke / 2;
  const share = target > 0 ? Math.min(1, Math.max(0, value / target)) : 0;
  return (
    <div className={`relative grid aspect-square place-items-center ${className}`}>
      <svg viewBox="0 0 100 100" className="absolute inset-0 -rotate-90" aria-hidden="true">
        <circle cx="50" cy="50" r={radius} fill="none" stroke="var(--sunken)" strokeWidth={stroke} />
        {share > 0 && (
          <circle
            cx="50"
            cy="50"
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth={stroke}
            strokeLinecap="round"
            pathLength={1}
            strokeDasharray={`${share} 1`}
            className="transition-[stroke-dasharray] duration-200"
          />
        )}
      </svg>
      <div className="relative text-center">{children}</div>
    </div>
  );
}
