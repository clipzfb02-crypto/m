import { toLocalTime } from "./dates";
import { itemNutrients } from "./nutrition";
import type { FoodItem, Meal, Slot } from "./types";

interface Labels {
  slot: Record<Slot, string>;
  source: Record<FoodItem["source"], string>;
}

const HEADER = ["Date", "Time", "Meal", "Food", "Amount", "Unit", "Calories (kcal)", "Protein (g)", "Carbs (g)", "Fat (g)", "Source"];

/** Text a spreadsheet would run as a formula gets a leading apostrophe, which makes it plain text. */
function textCell(value: string): string {
  const safe = /^[=+\-@\t\r\n]/.test(value) ? `'${value}` : value;
  return /[",;\t\r\n]/.test(safe) ? `"${safe.replaceAll('"', '""')}"` : safe;
}

/** Unknown stays blank: a zero would say the food has none. */
const numberCell = (value: number | undefined) => (value === undefined ? "" : String(Math.round(value * 100) / 100));

/** One row per food, oldest first. */
export function mealsToCsv(meals: Meal[], labels: Labels): string {
  const sorted = [...meals].sort((a, b) => a.localDate.localeCompare(b.localDate) || a.loggedAt.localeCompare(b.loggedAt));
  const rows = sorted.flatMap((meal) =>
    meal.items.map((item) => {
      const nutrients = itemNutrients(item);
      return [
        meal.localDate,
        toLocalTime(new Date(meal.loggedAt)),
        textCell(labels.slot[meal.slot]),
        textCell(item.name),
        numberCell(item.amount),
        item.unit,
        numberCell(nutrients.kcal),
        numberCell(nutrients.proteinG),
        numberCell(nutrients.carbsG),
        numberCell(nutrients.fatG),
        textCell(labels.source[item.source]),
      ];
    }),
  );
  return [HEADER, ...rows].map((row) => `${row.join(",")}\r\n`).join("");
}
