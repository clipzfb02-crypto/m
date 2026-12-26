export const KG_PER_LB = 0.45359237;
export const CM_PER_INCH = 2.54;

export const lbToKg = (lb: number) => lb * KG_PER_LB;
export const kgToLb = (kg: number) => kg / KG_PER_LB;
export const feetInchesToCm = (feet: number, inches: number) => (feet * 12 + inches) * CM_PER_INCH;

export function cmToFeetInches(cm: number): { feet: number; inches: number } {
  const total = Math.round(cm / CM_PER_INCH);
  return { feet: Math.floor(total / 12), inches: total % 12 };
}

/** Reads a typed number, accepting a decimal comma. Returns undefined if it isn't one. */
export function parseNumber(text: string): number | undefined {
  const cleaned = text.trim().replace(",", ".");
  return /^\d+(\.\d*)?$|^\.\d+$/.test(cleaned) ? Number(cleaned) : undefined;
}

const whole = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });
export const formatWhole = (n: number) => whole.format(Math.round(n) + 0);

/** Up to one decimal place with no separators, for putting back into an input. */
export const toInput = (n: number | undefined) => (n === undefined ? "" : String(Math.round(n * 10) / 10));

export function formatWeight(kg: number, units: "metric" | "imperial"): string {
  return units === "metric" ? `${toInput(kg)} kg` : `${toInput(kgToLb(kg))} lb`;
}

export function formatHeight(cm: number, units: "metric" | "imperial"): string {
  if (units === "metric") return `${toInput(cm)} cm`;
  const { feet, inches } = cmToFeetInches(cm);
  return `${feet} ft ${inches} in`;
}
