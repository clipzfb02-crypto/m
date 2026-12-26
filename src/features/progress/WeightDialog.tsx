import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import { weightLog } from "../../data/tracking";
import { isLocalDate } from "../../domain/dates";
import { weightSchema, type Units, type WeightEntry } from "../../domain/types";
import { formatWeight } from "../../domain/units";
import { Button } from "../../ui/button";
import { Field } from "../../ui/fields";
import { WeightField } from "../onboarding/BodyFields";
import { shortDay } from "./text";

interface Props {
  /** The weight to edit, or nothing to add one. */
  entry?: WeightEntry;
  all: WeightEntry[];
  units: Units;
  today: string;
  onDelete: (entry: WeightEntry) => void;
  onClose: () => void;
}

/** Render it to open it. Closing it puts focus back on the button that opened it. */
export function WeightDialog({ entry, all, units, today, onDelete, onClose }: Props) {
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();
  const [localDate, setLocalDate] = useState(entry?.localDate ?? today);
  const [kg, setKg] = useState(entry?.kg);
  const [errors, setErrors] = useState<{ kg?: string; date?: string; save?: string }>({});
  const replaced = all.find((other) => other.localDate === localDate && other.id !== entry?.id);

  useEffect(() => {
    if (!ref.current?.open) ref.current?.showModal();
  }, []);
  const close = () => ref.current?.close();

  const save = async (event: FormEvent) => {
    event.preventDefault();
    const validDate = isLocalDate(localDate) && localDate <= today;
    const validKg = weightSchema.shape.kg.safeParse(kg).data;
    if (!validDate || validKg === undefined) {
      setErrors({
        ...(!validDate && { date: "Choose today or an earlier day" }),
        ...(validKg === undefined && { kg: units === "metric" ? "Enter 30 to 350 kg" : "Enter 67 to 771 lb" }),
      });
      return;
    }
    try {
      await weightLog.save({ ...(entry && { id: entry.id }), localDate, kg: validKg });
      close();
    } catch {
      setErrors({ save: "This weight couldn't be saved. Your numbers are still here, so you can try again." });
    }
  };

  return (
    <dialog
      ref={ref}
      aria-labelledby={id}
      onClose={onClose}
      className="m-auto w-[min(24rem,calc(100%-2rem))] rounded-2xl bg-surface p-6 text-ink"
    >
      <h2 id={id} className="mb-4 text-xl font-bold">{entry ? "Edit weight" : "Add weight"}</h2>
      <form noValidate onSubmit={(event) => void save(event)}>
        <div className="mb-6 grid gap-4">
          <WeightField units={units} value={kg} onChange={setKg} error={errors.kg} />
          <Field
            label="Date"
            type="date"
            max={today}
            value={localDate}
            onChange={setLocalDate}
            error={errors.date}
            {...(replaced && { hint: `Replaces ${formatWeight(replaced.kg, units)} saved for ${shortDay(localDate, today)}.` })}
          />
        </div>
        {errors.save && <p role="alert" className="mb-4 text-sm font-medium text-danger">{errors.save}</p>}
        <div className="grid gap-2">
          <Button type="submit">Save weight</Button>
          <Button variant="secondary" onClick={close}>Cancel</Button>
          {entry && (
            <Button
              variant="danger"
              onClick={() => {
                close();
                onDelete(entry);
              }}
            >
              Delete weight
            </Button>
          )}
        </div>
      </form>
    </dialog>
  );
}
