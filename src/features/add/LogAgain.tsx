import { useLiveQuery } from "dexie-react-hooks";
import { useDeferredValue, useRef } from "react";
import { useNavigate } from "react-router";
import { meals } from "../../data/repositories";
import { addDays, toLocalTime, toTimestamp } from "../../domain/dates";
import { totalOf } from "../../domain/nutrition";
import { HISTORY_DAYS, repeatMeal, suggestMeals } from "../../domain/suggestions";
import type { Meal, Slot } from "../../domain/types";
import { formatWhole, toInput } from "../../domain/units";
import { Icon } from "../../ui/icons";
import { useToast } from "../../ui/toast";
import { homeFor } from "../meal/MealEditor";

const amounts = (meal: Meal) =>
  meal.items
    .map((item) => (item.unit === "g" ? `${toInput(item.amount)} g` : `${toInput(item.amount)} ${item.amount === 1 ? "serving" : "servings"}`))
    .join(" + ");

interface Props {
  localDate: string;
  today: string;
  slot: Slot;
  query: string;
}

/** Past meals, logged again with one tap. */
export function LogAgain({ localDate, today, slot, query }: Props) {
  const navigate = useNavigate();
  const showToast = useToast();
  const busy = useRef(false);
  const search = useDeferredValue(query);
  const history = useLiveQuery(() => meals.between(addDays(localDate, -HISTORY_DAYS), localDate), [localDate]);
  if (!history || history.length === 0) return null;
  const suggestions = suggestMeals(history, { localDate, slot, query: search });
  if (suggestions.length === 0) return null;

  const log = async (meal: Meal) => {
    if (busy.current) return;
    busy.current = true;
    const now = new Date();
    const copy = repeatMeal(meal, { localDate, slot, loggedAt: toTimestamp(localDate, toLocalTime(now)), now: now.toISOString() });
    try {
      await meals.save(copy);
      showToast({ message: `${meal.name} added`, action: { label: "Undo", run: () => void meals.remove(copy.id) } });
      void navigate(homeFor(localDate, today), { replace: true });
    } catch {
      busy.current = false;
      showToast({ message: "That couldn't be saved. Try again." });
    }
  };

  return (
    <section aria-labelledby="log-again">
      <h2 id="log-again" className="mb-2 text-lg font-bold">{search.trim() ? "From your diary" : "Log again"}</h2>
      <ul className="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface">
        {suggestions.map((meal) => (
          <li key={meal.id}>
            <button type="button" onClick={() => void log(meal)} className="flex w-full items-center gap-4 px-4 py-3 text-left -outline-offset-3 hover:bg-sunken">
              <span className="min-w-0 flex-1">
                <span className="block font-semibold break-words">{meal.name}</span>
                <span className="block text-sm text-muted tabular-nums">{amounts(meal)}</span>
              </span>
              <span className="shrink-0 font-bold tabular-nums">{formatWhole(totalOf(meal.items).kcal)} <span className="text-xs font-normal text-muted">kcal</span></span>
              <Icon name="plus" className="size-5 text-accent" />
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}
