import type { Slot } from "./types";

const pad = (n: number, width = 2) => String(n).padStart(width, "0");

export function toLocalDate(date: Date): string {
  return `${pad(date.getFullYear(), 4)}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

export function toLocalTime(date: Date): string {
  return `${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

/** Combines a local day and "HH:MM" into a UTC timestamp. */
export function toTimestamp(localDate: string, time: string): string {
  return new Date(`${localDate}T${time}:00`).toISOString();
}

export function isLocalDate(value: string | null | undefined): value is string {
  if (!value || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const date = new Date(`${value}T00:00:00Z`);
  return !Number.isNaN(date.getTime()) && date.toISOString().startsWith(value);
}

// Calendar maths is done in UTC so 23- and 25-hour days can't skip or repeat a date.
const asUtc = (localDate: string) => new Date(`${localDate}T00:00:00Z`);

export function addDays(localDate: string, days: number): string {
  const date = asUtc(localDate);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}

/** The Monday-to-Sunday week containing the given day. */
export function weekOf(localDate: string): string[] {
  const mondayOffset = (asUtc(localDate).getUTCDay() + 6) % 7;
  const monday = addDays(localDate, -mondayOffset);
  return Array.from({ length: 7 }, (_, i) => addDays(monday, i));
}

export function ageOn(birthDate: string, onDate: string): number {
  const years = Number(onDate.slice(0, 4)) - Number(birthDate.slice(0, 4));
  return onDate.slice(5) < birthDate.slice(5) ? years - 1 : years;
}

export function formatDay(localDate: string, options: Intl.DateTimeFormatOptions): string {
  return new Intl.DateTimeFormat("en-US", { ...options, timeZone: "UTC" }).format(asUtc(localDate));
}

export function relativeDay(localDate: string, today: string): string {
  if (localDate === today) return "Today";
  if (localDate === addDays(today, -1)) return "Yesterday";
  return formatDay(localDate, { weekday: "short", month: "short", day: "numeric" });
}

export function slotForTime(time: string): Slot {
  const hour = Number(time.slice(0, 2));
  if (hour >= 4 && hour < 11) return "breakfast";
  if (hour >= 11 && hour < 15) return "lunch";
  if (hour >= 17 && hour < 22) return "dinner";
  return "snack";
}
