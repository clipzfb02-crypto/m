/** Round numbers that cover a range of values, lowest first. */
export function niceTicks(min: number, max: number, smallestStep: number): number[] {
  const rough = Math.max((max - min) / 3, smallestStep);
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = ([1, 2, 5, 10].find((n) => n * power >= rough * 0.999) ?? 10) * power;
  const first = Math.floor(min / step);
  const last = Math.max(Math.ceil(max / step), first + 1);
  return Array.from({ length: last - first + 1 }, (_, i) => (first + i) * step);
}
