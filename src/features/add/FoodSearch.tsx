import { useEffect, useState } from "react";
import { errorSchema } from "../../../shared/estimate";
import { foodSearchResponseSchema, MAX_QUERY, MIN_QUERY, type FoodResult } from "../../../shared/foods";
import { formatWhole } from "../../domain/units";
import { send } from "../../services/estimates";
import { Button } from "../../ui/button";
import { Notice } from "../../ui/page";
import { SOURCE_LABEL } from "../meal/labels";

const DEBOUNCE_MS = 300;
const GIVE_UP_MS = 15_000;

type Answer = { foods: FoodResult[] } | { problem: string; retryable: boolean };

async function search(query: string, signal: AbortSignal): Promise<Answer> {
  try {
    const response = await send(`/api/foods?q=${encodeURIComponent(query)}`, { signal });
    const body: unknown = await response.json().catch(() => null);
    const results = foodSearchResponseSchema.safeParse(body);
    if (response.ok && results.success) return results.data;
    const failure = errorSchema.safeParse(body).data?.error;
    return failure
      ? { problem: failure.message, retryable: failure.retryable }
      : { problem: "Food search had a problem. Try again.", retryable: true };
  } catch {
    return {
      problem: navigator.onLine
        ? "Food search couldn't be reached. Try again."
        : "You're offline. Searching needs a connection, but you can still type the numbers.",
      retryable: true,
    };
  }
}

interface FoodSearchProps {
  query: string;
  onPick: (food: FoodResult) => void;
}

export function FoodSearch({ query, onPick }: FoodSearchProps) {
  const term = query.trim().slice(0, MAX_QUERY);
  const [attempt, setAttempt] = useState(0);
  const [latest, setLatest] = useState<{ key: string; answer: Answer }>();
  const key = `${attempt} ${term}`;

  useEffect(() => {
    if (term.length < MIN_QUERY) return;
    let stale = false;
    const controller = new AbortController();
    const giveUp = setTimeout(() => controller.abort(), GIVE_UP_MS);
    const wait = setTimeout(() => {
      void search(term, controller.signal).then((answer) => {
        if (!stale) setLatest({ key, answer });
      });
    }, DEBOUNCE_MS);
    return () => {
      stale = true;
      clearTimeout(wait);
      clearTimeout(giveUp);
      controller.abort();
    };
  }, [term, key]);

  if (term.length < MIN_QUERY) return null;

  // An answer to anything but the current text counts as still searching.
  const answer = latest?.key === key ? latest.answer : undefined;
  if (answer && "problem" in answer) {
    return (
      <Notice>
        <p role="alert">{answer.problem}</p>
        {answer.retryable && <Button variant="quiet" className="-ml-5 mt-1" onClick={() => setAttempt((n) => n + 1)}>Try again</Button>}
      </Notice>
    );
  }
  const foods = answer?.foods ?? [];
  const status = !answer ? "Searching…"
    : foods.length === 0 ? `No foods found for “${term}”. Try fewer or different words.`
    : `${foods.length} ${foods.length === 1 ? "food" : "foods"} found`;
  return (
    <div>
      <p role="status" className="mb-2 px-1 text-sm break-words text-muted">{status}</p>
      {foods.length > 0 && (
        <ul className="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface">
          {foods.map((food) => (
            <li key={food.source + food.sourceId}>
              <button
                type="button"
                onClick={() => onPick(food)}
                className="flex min-h-14 w-full items-center justify-between gap-4 px-4 py-3 text-left -outline-offset-3 hover:bg-sunken"
              >
                <span className="min-w-0">
                  <span className="block font-semibold break-words">{food.name}</span>
                  <span className="block text-sm break-words text-muted">
                    {food.brand && `${food.brand} · `}{SOURCE_LABEL[food.source]}
                  </span>
                </span>
                <span className="shrink-0 text-right tabular-nums">
                  <span className="block text-lg font-bold">{formatWhole(food.per100g.kcal)}</span>
                  <span className="block text-xs text-muted">kcal per 100 {food.measure}</span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
