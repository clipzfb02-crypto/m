import { useLiveQuery } from "dexie-react-hooks";
import { useEffect, useRef, useState } from "react";
import { useBlocker, useNavigate } from "react-router";
import type { Question } from "../../../shared/estimate";
import { useToday } from "../../app/useToday";
import { favorites, meals, preferences } from "../../data/repositories";
import { isLocalDate, slotForTime, toLocalTime, toTimestamp } from "../../domain/dates";
import { newId } from "../../domain/id";
import { mealName, totalOf } from "../../domain/nutrition";
import { SLOTS, type Meal, type Slot } from "../../domain/types";
import { formatWhole } from "../../domain/units";
import { Button } from "../../ui/button";
import { ConfirmDialog } from "../../ui/dialog";
import { Field, Segmented } from "../../ui/fields";
import { Icon } from "../../ui/icons";
import { Page, PageHeader } from "../../ui/page";
import { BlobImage, StoredPhoto } from "../../ui/photo";
import { useToast } from "../../ui/toast";
import { FoodFinder } from "../add/FoodFinder";
import { FoodCard } from "./FoodCard";
import { FoodRow } from "./FoodRow";
import { changeAnswer, emptyForm, formFrom, isBlank, kcalRange, toItem, validate, type FoodForm, type FormErrors } from "./form";
import { SLOT_LABEL } from "./labels";
import { Questions } from "./Questions";

/** What a new meal starts from. */
export interface MealDraft {
  localDate: string;
  slot: Slot;
  foods?: FoodForm[];
  photo?: Blob | undefined;
  estimate?: { questions: Question[]; source: "ai_photo" | "ai_text" | "demo" };
}

export const homeFor = (localDate: string, today: string) => (localDate === today ? "/" : `/?date=${localDate}`);

/** Favorites hold the meal as it was last saved, not changes still being made. */
function FavoriteButton({ meal }: { meal: Meal }) {
  const showToast = useToast();
  const starred = useLiveQuery(() => favorites.has(meal.name), [meal.name]);
  if (starred === undefined) return null;
  const toggle = () =>
    (starred ? favorites.remove(meal.name) : favorites.save(meal, new Date())).catch(() =>
      showToast({ message: "That couldn't be saved. Try again." }));
  return (
    <Button variant="secondary" onClick={() => void toggle()}>
      <Icon name="star" className="size-5" />
      {starred ? "Remove from favorites" : "Save as a favorite"}
    </Button>
  );
}

type Props = ({ meal: Meal; draft?: never } | { meal?: never; draft: MealDraft }) & {
  /** Estimates the same photo or description again with an extra detail. */
  onAddDetail?: (detail: string) => void;
};

export function MealEditor({ meal, draft, onAddDetail }: Props) {
  const today = useToday();
  const navigate = useNavigate();
  const showToast = useToast();

  const [initial] = useState(() => {
    const time = toLocalTime(meal ? new Date(meal.loggedAt) : new Date());
    return {
      localDate: meal?.localDate ?? draft?.localDate ?? today,
      time,
      slot: meal?.slot ?? draft?.slot ?? slotForTime(time),
      foods: meal ? meal.items.map(formFrom) : (draft?.foods ?? [emptyForm()]),
    };
  });
  const [localDate, setLocalDate] = useState(initial.localDate);
  const [time, setTime] = useState(initial.time);
  const [slot, setSlot] = useState(initial.slot);
  const [foods, setFoods] = useState<FoodForm[]>(initial.foods);
  // New and lone foods open fully; estimated and multi-food meals start as compact rows.
  const [open, setOpen] = useState<string[]>(() =>
    initial.foods.filter((food) => !food.saved || food.servings || (meal && initial.foods.length === 1)).map((food) => food.id));
  const questions = draft?.estimate?.questions ?? [];
  const [answers, setAnswers] = useState<number[]>(() => questions.map(() => 0));
  const [detail, setDetail] = useState("");
  const [showErrors, setShowErrors] = useState(false);
  const [problem, setProblem] = useState("");
  const [saving, setSaving] = useState(false);
  const formRef = useRef<HTMLFormElement>(null);
  const leaving = useRef(false);
  const busy = useRef(false);

  const [finding, setFinding] = useState(false);

  const errors = foods.map(validate);
  const dateError = !isLocalDate(localDate) ? "Enter a date" : localDate > today ? "Choose today or earlier" : undefined;
  const timeError = /^\d{2}:\d{2}/.test(time) ? undefined : "Enter a time";
  const errorCount =
    errors.reduce((sum, e: FormErrors) => sum + Object.keys(e).length, 0) + (dateError ? 1 : 0) + (timeError ? 1 : 0);
  // A food counts towards the total as soon as its numbers are valid, even before it has a name.
  const countable = foods.filter((_, i) => Object.keys(errors[i] ?? {}).every((field) => field === "name"));
  const total = totalOf(countable.map(toItem));

  const range = kcalRange(foods);

  const dirty =
    draft?.estimate !== undefined || foods !== initial.foods || localDate !== initial.localDate || time !== initial.time || slot !== initial.slot;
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
      setOpen([...open, ...foods.filter((_, i) => Object.keys(errors[i] ?? {}).length > 0).map((food) => food.id)]);
      setProblem(errorCount === 1 ? "Fix 1 field to save this meal." : `Fix ${errorCount} fields to save this meal.`);
      requestAnimationFrame(() => formRef.current?.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus());
      return;
    }
    // State updates too late to stop a quick double tap.
    if (busy.current) return;
    busy.current = true;
    setSaving(true);
    const items = foods.map(toItem);
    const now = new Date().toISOString();
    // Keep the original timestamp unless it was edited, so travelling can't shift it.
    const moved = !meal || localDate !== initial.localDate || time !== initial.time;
    try {
      const photo = draft?.photo && (await preferences.keepPhotos()) ? draft.photo : undefined;
      const photoId = photo ? newId() : meal?.photoId;
      await meals.save({
        ...meal,
        ...(photoId && { photoId }),
        id: meal?.id ?? newId(),
        localDate,
        loggedAt: moved ? toTimestamp(localDate, time.slice(0, 5)) : meal.loggedAt,
        slot,
        name: mealName(items),
        items,
        createdAt: meal?.createdAt ?? now,
        updatedAt: now,
      }, photo);
      leave(homeFor(localDate, today));
    } catch {
      busy.current = false;
      setSaving(false);
      setProblem("The meal couldn't be saved. Your entries are still here, so try again.");
    }
  };

  const remove = async () => {
    if (!meal || busy.current) return;
    busy.current = true;
    try {
      const photo = await meals.remove(meal.id);
      showToast({
        message: "Meal deleted",
        action: {
          label: "Undo",
          run: () => {
            meals.save(meal, photo).catch(() => showToast({ message: "The meal couldn't be restored" }));
          },
        },
      });
      leave(homeFor(meal.localDate, today));
    } catch {
      busy.current = false;
      setProblem("The meal couldn't be deleted. Try again.");
    }
  };

  const discard = blocker.state === "blocked" && (
    <ConfirmDialog
      title="Discard your changes?"
      body="This meal hasn't been saved."
      cancelLabel="Keep editing"
      confirmLabel="Discard changes"
      onCancel={() => blocker.reset()}
      onConfirm={() => blocker.proceed()}
    />
  );

  if (finding) {
    return (
      <>
        <FoodFinder
          onFood={(added) => {
            setFoods([...foods.filter((food) => !isBlank(food)), added]);
            setOpen([...open, added.id]);
            setFinding(false);
          }}
          onCancel={() => setFinding(false)}
        />
        {discard}
      </>
    );
  }

  return (
    <Page>
      <PageHeader title={meal ? "Edit meal" : draft.estimate ? "Check your meal" : "Add a meal"} back={{ to: homeFor(initial.localDate, today), label: "Diary" }} />
      <form
        ref={formRef}
        noValidate
        className="grid gap-5 pb-36"
        onSubmit={(event) => {
          event.preventDefault();
          void save();
        }}
      >
        {draft?.photo && <BlobImage blob={draft.photo} alt="Your meal" className="aspect-video w-full rounded-2xl" />}
        {meal?.photoId && <StoredPhoto id={meal.photoId} alt="Your meal" className="aspect-video w-full rounded-2xl" />}
        {draft?.estimate && (
          <div>
            <p className="text-2xl font-bold tracking-tight tabular-nums">About {formatWhole(total.kcal)} kcal</p>
            {range && (
              <p className="text-muted tabular-nums">
                Could be {formatWhole(range.low)} to {formatWhole(range.high)}.
              </p>
            )}
            {draft.estimate.source === "demo" && (
              <p className="mt-2 rounded-xl border border-line bg-sunken px-4 py-3 text-sm">
                <strong>Demo data.</strong> These are sample foods, not an estimate of your meal.
              </p>
            )}
          </div>
        )}
        <Questions
          questions={questions}
          answers={answers}
          onAnswer={(position, option) => {
            const question = questions[position];
            if (!question || !draft?.estimate) return;
            setFoods(changeAnswer(foods, question, position, answers[position] ?? 0, option, draft.estimate.source));
            setAnswers(answers.map((answer, i) => (i === position ? option : answer)));
          }}
        />
        {foods.map((food, index) => food.saved && !open.includes(food.id) ? (
          <FoodRow
            key={food.id}
            form={food}
            onChange={(next) => setFoods(foods.map((f) => (f.id === next.id ? next : f)))}
            onOpen={() => setOpen([...open, food.id])}
          />
        ) : (
          <FoodCard
            key={food.id}
            form={food}
            title={foods.length === 1 ? "Food" : `Food ${index + 1}`}
            errors={showErrors ? (errors[index] ?? {}) : {}}
            onChange={(next) => setFoods(foods.map((f) => (f.id === next.id ? next : f)))}
            onRemove={foods.length > 1 ? () => setFoods(foods.filter((f) => f.id !== food.id)) : undefined}
          />
        ))}
        <div className="grid grid-cols-2 gap-3">
        <Button variant="secondary" onClick={() => setFinding(true)}>
          <Icon name="search" className="size-5" />
          Find a food
        </Button>
        <Button
          variant="secondary"
          onClick={() => {
            const added = emptyForm();
            setFoods([...foods, added]);
            setOpen([...open, added.id]);
          }}
        >
          <Icon name="plus" className="size-5" />
          Type a food
        </Button>
        </div>
        {onAddDetail && (
          <div className="grid gap-2">
            <Field
              label="Something missing?"
              placeholder="It also had cheese inside"
              hint="Estimates again with this detail. Changes you made above are replaced."
              maxLength={200}
              value={detail}
              onChange={setDetail}
            />
            <Button variant="secondary" disabled={!detail.trim()} onClick={() => onAddDetail(detail.trim())}>Estimate again</Button>
          </div>
        )}
        <Segmented
          legend="Meal"
          options={SLOTS.map((value) => ({ value, label: SLOT_LABEL[value] }))}
          value={slot}
          onChange={setSlot}
        />
        <div className="grid grid-cols-2 items-start gap-3">
          <Field label="Date" type="date" max={today} value={localDate} onChange={setLocalDate} error={dateError} />
          <Field label="Time" type="time" value={time} onChange={setTime} error={timeError} />
        </div>
        {meal && <FavoriteButton meal={meal} />}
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
      {discard}
    </Page>
  );
}
