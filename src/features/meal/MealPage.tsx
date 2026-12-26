import { useLiveQuery } from "dexie-react-hooks";
import { useEffect, useRef, useState } from "react";
import { useBlocker, useNavigate, useParams, useSearchParams } from "react-router";
import { NotFound } from "../../app/problems";
import { useToday } from "../../app/useToday";
import { meals } from "../../data/repositories";
import { isLocalDate, slotForTime, toLocalTime, toTimestamp } from "../../domain/dates";
import { newId } from "../../domain/id";
import { mealName, totalOf } from "../../domain/nutrition";
import { SLOTS, type Meal } from "../../domain/types";
import { formatWhole } from "../../domain/units";
import { Button } from "../../ui/button";
import { ConfirmDialog } from "../../ui/dialog";
import { Field, Segmented } from "../../ui/fields";
import { Icon } from "../../ui/icons";
import { Page, PageHeader } from "../../ui/page";
import { useToast } from "../../ui/toast";
import { FoodCard } from "./FoodCard";
import { emptyForm, formFrom, toItem, validate, type FoodForm, type FormErrors } from "./form";
import { SLOT_LABEL } from "./labels";

export function MealPage() {
  const { id } = useParams();
  const meal = useLiveQuery(async () => (id ? meals.get(id) : undefined), [id]);
  // The editor keeps its own copy, so it isn't reset or unmounted by its own save or delete.
  const [opened, setOpened] = useState<Meal>();
  if (id && meal && opened?.id !== id) setOpened(meal);

  if (!id) return <MealEditor key="new" />;
  if (opened?.id === id) return <MealEditor key={id} meal={opened} />;
  return meal === null ? <NotFound /> : null;
}

const homeFor = (localDate: string, today: string) => (localDate === today ? "/" : `/?date=${localDate}`);

function MealEditor({ meal }: { meal?: Meal }) {
  const today = useToday();
  const navigate = useNavigate();
  const showToast = useToast();
  const [params] = useSearchParams();

  const [initial] = useState(() => {
    const requested = params.get("date");
    const time = toLocalTime(meal ? new Date(meal.loggedAt) : new Date());
    return {
      localDate: meal?.localDate ?? (isLocalDate(requested) && requested <= today ? requested : today),
      time,
      slot: meal?.slot ?? slotForTime(time),
      foods: meal ? meal.items.map(formFrom) : [emptyForm()],
    };
  });
  const [localDate, setLocalDate] = useState(initial.localDate);
  const [time, setTime] = useState(initial.time);
  const [slot, setSlot] = useState(initial.slot);
  const [foods, setFoods] = useState<FoodForm[]>(initial.foods);
  const [showErrors, setShowErrors] = useState(false);
  const [problem, setProblem] = useState("");
  const [saving, setSaving] = useState(false);
  const formRef = useRef<HTMLFormElement>(null);
  const leaving = useRef(false);

  const errors = foods.map(validate);
  const dateError = !isLocalDate(localDate) ? "Enter a date" : localDate > today ? "Choose today or earlier" : undefined;
  const timeError = /^\d{2}:\d{2}/.test(time) ? undefined : "Enter a time";
  const errorCount =
    errors.reduce((sum, e: FormErrors) => sum + Object.keys(e).length, 0) + (dateError ? 1 : 0) + (timeError ? 1 : 0);
  // A food counts towards the total as soon as its numbers are valid, even before it has a name.
  const countable = foods.filter((_, i) => Object.keys(errors[i] ?? {}).every((field) => field === "name"));
  const total = totalOf(countable.map(toItem));

  const dirty =
    foods !== initial.foods || localDate !== initial.localDate || time !== initial.time || slot !== initial.slot;
  const blocker = useBlocker(() => dirty && !leaving.current);
  useEffect(() => {
    if (!dirty) return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  const leave = (to: string) => {
    leaving.current = true;
    void navigate(to, { replace: true });
  };

  const save = async () => {
    if (errorCount > 0) {
      setShowErrors(true);
      setProblem(errorCount === 1 ? "Fix 1 field to save this meal." : `Fix ${errorCount} fields to save this meal.`);
      requestAnimationFrame(() => formRef.current?.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus());
      return;
    }
    setSaving(true);
    const items = foods.map(toItem);
    const now = new Date().toISOString();
    // Keep the original timestamp unless it was edited, so travelling can't shift it.
    const moved = !meal || localDate !== initial.localDate || time !== initial.time;
    try {
      await meals.save({
        ...meal,
        id: meal?.id ?? newId(),
        localDate,
        loggedAt: moved ? toTimestamp(localDate, time.slice(0, 5)) : meal.loggedAt,
        slot,
        name: mealName(items),
        items,
        createdAt: meal?.createdAt ?? now,
        updatedAt: now,
      });
      showToast({ message: "Meal saved" });
      leave(homeFor(localDate, today));
    } catch {
      setSaving(false);
      setProblem("The meal couldn't be saved. Your entries are still here, so try again.");
    }
  };

  const remove = async () => {
    if (!meal) return;
    try {
      await meals.remove(meal.id);
      showToast({
        message: "Meal deleted",
        action: {
          label: "Undo",
          run: () => {
            meals.save(meal).catch(() => showToast({ message: "The meal couldn't be restored" }));
          },
        },
      });
      leave(homeFor(meal.localDate, today));
    } catch {
      setProblem("The meal couldn't be deleted. Try again.");
    }
  };

  return (
    <Page>
      <PageHeader title={meal ? "Edit meal" : "Add a meal"} back={{ to: homeFor(initial.localDate, today), label: "Diary" }} />
      <form
        ref={formRef}
        noValidate
        className="grid gap-5 pb-36"
        onSubmit={(event) => {
          event.preventDefault();
          void save();
        }}
      >
        <Segmented
          legend="Meal"
          hideLegend
          options={SLOTS.map((value) => ({ value, label: SLOT_LABEL[value] }))}
          value={slot}
          onChange={setSlot}
        />
        {foods.map((food, index) => (
          <FoodCard
            key={food.id}
            form={food}
            title={foods.length === 1 ? "Food" : `Food ${index + 1}`}
            errors={showErrors ? (errors[index] ?? {}) : {}}
            onChange={(next) => setFoods(foods.map((f) => (f.id === next.id ? next : f)))}
            onRemove={foods.length > 1 ? () => setFoods(foods.filter((f) => f.id !== food.id)) : undefined}
          />
        ))}
        <Button variant="secondary" onClick={() => setFoods([...foods, emptyForm()])}>
          <Icon name="plus" className="size-5" />
          Add another food
        </Button>
        <div className="grid grid-cols-2 items-start gap-3">
          <Field label="Date" type="date" max={today} value={localDate} onChange={setLocalDate} error={dateError} />
          <Field label="Time" type="time" value={time} onChange={setTime} error={timeError} />
        </div>
        {meal && <Button variant="danger" onClick={() => void remove()}>Delete meal</Button>}

        <div className="fixed inset-x-0 bottom-0 z-10 border-t border-line bg-surface px-4 pt-3 pb-[calc(0.75rem+env(safe-area-inset-bottom))]">
          <div className="mx-auto max-w-md">
            <p role="alert" className="text-sm font-medium text-danger">{problem && (errorCount > 0 || !showErrors) ? problem : ""}</p>
            <div className="flex items-center justify-between gap-4">
              <p aria-live="polite" className="tabular-nums">
                <span className="text-2xl font-bold">{formatWhole(total.kcal)}</span> kcal
                <span className="block text-xs text-muted">
                  P {formatWhole(total.proteinG)}g · C {formatWhole(total.carbsG)}g · F {formatWhole(total.fatG)}g
                </span>
              </p>
              <Button type="submit" disabled={saving}>{saving ? "Saving…" : "Save meal"}</Button>
            </div>
          </div>
        </div>
      </form>
      {blocker.state === "blocked" && (
        <ConfirmDialog
          title="Discard your changes?"
          body="This meal hasn't been saved."
          cancelLabel="Keep editing"
          confirmLabel="Discard changes"
          onCancel={() => blocker.reset()}
          onConfirm={() => blocker.proceed()}
        />
      )}
    </Page>
  );
}
