import { useLiveQuery } from "dexie-react-hooks";
import { useDeferredValue, useId, useRef } from "react";
import { useNavigate } from "react-router";
import { favorites, meals } from "../../data/repositories";
import { addDays, toLocalTime, toTimestamp } from "../../domain/dates";
import { totalOf } from "../../domain/nutrition";
import { HISTORY_DAYS, repeatMeal, suggestMeals } from "../../domain/suggestions";
import type { Meal, Slot } from "../../domain/types";
import { formatWhole } from "../../domain/units";
import { Icon } from "../../ui/icons";
import { useToast } from "../../ui/toast";
import { amountLabel } from "../meal/labels";
import { homeFor } from "../meal/MealEditor";

interface Props {
  localDate: string;
  today: string;
  slot: Slot;
  query: string;
}

type Repeatable = Pick<Meal, "id" | "name" | "items">;

/** Favorites and past meals, logged again with one tap. */
export function LogAgain({ localDate, today, slot, query }: Props) {
  const navigate = useNavigate();
  const showToast = useToast();
  const busy = useRef(false);
  const search = useDeferredValue(query).trim();
  const saved = useLiveQuery(
    async () => ({ history: await meals.between(addDays(localDate, -HISTORY_DAYS), localDate), favorites: await favorites.all() }),
    [localDate],
  );
  if (!saved) return null;
  const words = search.toLowerCase().split(/\s+/);
  const starred = saved.favorites.filter(({ name }) => words.every((word) => name.toLowerCase().includes(word)));
  const names = new Set(starred.map(({ id }) => id));
  const past = suggestMeals(saved.history, { localDate, slot, query: search }).filter(({ name }) => !names.has(name.trim().toLowerCase()));

  const log = async (meal: Repeatable) => {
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
    <>
      <Repeats title="Favorites" list={starred} onPick={log} />
      <Repeats title={search ? "From your diary" : "Log again"} list={past} onPick={log} />
    </>
  );
}

function Repeats({ title, list, onPick }: { title: string; list: Repeatable[]; onPick: (meal: Repeatable) => Promise<void> }) {
  const id = useId();
  if (list.length === 0) return null;
  return (
    <section aria-labelledby={id}>
      <h2 id={id} className="mb-2 text-lg font-bold">{title}</h2>
      <ul className="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface">
        {list.map((meal) => (
          <li key={meal.id}>
            <button type="button" onClick={() => void onPick(meal)} className="flex w-full items-center gap-4 px-4 py-3 text-left -outline-offset-3 hover:bg-sunken">
              <span className="min-w-0 flex-1">
                <span className="block font-semibold break-words">{meal.name}</span>
                <span className="block text-sm text-muted tabular-nums">{meal.items.map(amountLabel).join(" + ")}</span>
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
