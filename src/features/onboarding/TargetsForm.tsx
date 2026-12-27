import { useState } from "react";
import { kcalFromMacros } from "../../domain/nutrition";
import type { TargetValues } from "../../domain/types";
import { formatWhole, parseNumber, toInput } from "../../domain/units";
import { Button } from "../../ui/button";
import { NumberField } from "../../ui/fields";
import { Notice } from "../../ui/page";

const FIELDS = [
  { key: "kcal", label: "Calories a day", suffix: "kcal", min: 800, max: 10_000 },
  { key: "proteinG", label: "Protein", suffix: "g", min: 0, max: 1000 },
  { key: "carbsG", label: "Carbs", suffix: "g", min: 0, max: 2000 },
  { key: "fatG", label: "Fat", suffix: "g", min: 0, max: 1000 },
] as const;

interface Props {
  initial?: TargetValues | undefined;
  submitLabel: string;
  onSubmit: (values: TargetValues) => Promise<void>;
}

/** Lets the user set their own daily targets. */
export function TargetsForm({ initial, submitLabel, onSubmit }: Props) {
  const [text, setText] = useState({
    kcal: toInput(initial?.kcal),
    proteinG: toInput(initial?.proteinG),
    carbsG: toInput(initial?.carbsG),
    fatG: toInput(initial?.fatG),
  });
  const [showErrors, setShowErrors] = useState(false);
  const [failed, setFailed] = useState(false);

  const values = {
    kcal: parseNumber(text.kcal),
    proteinG: parseNumber(text.proteinG),
    carbsG: parseNumber(text.carbsG),
    fatG: parseNumber(text.fatG),
  };
  const errorFor = ({ key, min, max }: (typeof FIELDS)[number]) => {
    const value = values[key];
    return value === undefined || value < min || value > max ? `Enter ${min} to ${max}` : undefined;
  };
  const valid = FIELDS.every((field) => !errorFor(field));
  const complete = valid ? (values as TargetValues) : undefined;
  const fromMacros = complete && kcalFromMacros(complete);

  return (
    <form
      noValidate
      className="grid gap-4"
      onSubmit={(event) => {
        event.preventDefault();
        if (!complete) {
          setShowErrors(true);
          const form = event.currentTarget;
          requestAnimationFrame(() => form.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus());
          return;
        }
        onSubmit(complete).catch(() => setFailed(true));
      }}
    >
      {FIELDS.map((field) => (
        <NumberField
          key={field.key}
          label={field.label}
          suffix={field.suffix}
          value={text[field.key]}
          onChange={(value) => setText({ ...text, [field.key]: value })}
          error={showErrors ? errorFor(field) : undefined}
        />
      ))}
      {complete && complete.kcal < 1200 && (
        <Notice>A target this low should come from a doctor or dietitian.</Notice>
      )}
      {complete && fromMacros !== undefined && Math.abs(fromMacros - complete.kcal) > 50 && (
        <Notice>
          These macros add up to {formatWhole(fromMacros)} kcal, not {formatWhole(complete.kcal)}. You can still save them.
        </Notice>
      )}
      {failed && <p role="alert" className="font-medium text-danger">Your targets couldn't be saved. Try again.</p>}
      <Button type="submit" className="mt-2">{submitLabel}</Button>
    </form>
  );
}
