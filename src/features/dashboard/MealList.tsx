import { Link } from "react-router";
import { toLocalTime } from "../../domain/dates";
import { totalOf, totalOfMeals } from "../../domain/nutrition";
import { SLOTS, type Meal } from "../../domain/types";
import { formatWhole } from "../../domain/units";
import { SLOT_LABEL, SOURCE_LABEL } from "../meal/labels";

const formatTime = (iso: string) => {
  const [hour = 0, minute = 0] = toLocalTime(new Date(iso)).split(":").map(Number);
  return `${hour % 12 || 12}:${String(minute).padStart(2, "0")} ${hour < 12 ? "AM" : "PM"}`;
};

export function MealList({ meals }: { meals: Meal[] }) {
  return SLOTS.map((slot) => {
    const inSlot = meals.filter((meal) => meal.slot === slot);
    if (inSlot.length === 0) return null;
    return (
      <section key={slot} aria-labelledby={`slot-${slot}`} className="mb-6">
        <div className="mb-2 flex items-baseline justify-between px-1">
          <h2 id={`slot-${slot}`} className="text-lg font-bold">{SLOT_LABEL[slot]}</h2>
          <p className="text-sm text-muted tabular-nums">{formatWhole(totalOfMeals(inSlot).kcal)} kcal</p>
        </div>
        <ul className="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface">
          {inSlot.map((meal) => {
            const total = totalOf(meal.items);
            const sources = [...new Set(meal.items.map((item) => SOURCE_LABEL[item.source]))].join(", ");
            return (
              <li key={meal.id}>
                <Link to={`/meal/${meal.id}`} className="flex items-center justify-between gap-4 px-4 py-3 -outline-offset-3 hover:bg-sunken">
                  <span className="min-w-0">
                    <span className="block font-semibold break-words">{meal.name}</span>
                    <span className="block text-sm text-muted">{formatTime(meal.loggedAt)} · {sources}</span>
                  </span>
                  <span className="shrink-0 text-right tabular-nums">
                    <span className="block text-lg font-bold">{formatWhole(total.kcal)}</span>
                    <span className="block text-xs text-muted">kcal</span>
                  </span>
                </Link>
              </li>
            );
          })}
        </ul>
      </section>
    );
  });
}
