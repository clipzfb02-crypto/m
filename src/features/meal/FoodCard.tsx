import { checkNutrients } from "../../domain/nutrition";
import { parseNumber } from "../../domain/units";
import { Button } from "../../ui/button";
import { Field, NumberField, Segmented } from "../../ui/fields";
import { Notice } from "../../ui/page";
import { PortionButtons } from "./FoodRow";
import { SOURCE_LABEL } from "./labels";
import { changeText, changeUnit, typedNutrients, type FoodForm, type FormErrors } from "./form";

export const WARNING = {
  macros_exceed_weight: "Check this: the protein, carbs and fat add up to more than the food weighs.",
  very_large: "Check this: that's a lot for one food.",
  kcal_mismatch:
    "Check this: the calories don't match the protein, carbs and fat. Alcohol and fiber can cause this, so you can still save.",
};

const Dot = ({ color }: { color: string }) => (
  <span aria-hidden="true" className={`mr-1.5 inline-block size-2.5 rounded-full ${color}`} />
);

interface Props {
  form: FoodForm;
  title: string;
  errors: FormErrors;
  onChange: (form: FoodForm) => void;
  onRemove?: (() => void) | undefined;
}

export function FoodCard({ form, title, errors, onChange, onRemove }: Props) {
  const text = (field: Parameters<typeof changeText>[1]) => ({
    value: form[field],
    error: errors[field],
    onChange: (value: string) => onChange(changeText(form, field, value)),
  });
  const measure = form.saved?.measure ?? "g";
  const typed = typedNutrients(form);
  const warning = typed && checkNutrients(typed, form.unit === "g" && measure === "g" ? parseNumber(form.amount) : undefined);

  return (
    <section aria-label={title} className="rounded-2xl border border-line bg-surface p-4">
      <div className="mb-3 flex min-h-11 items-center justify-between">
        <h2 className="font-bold">{title}</h2>
        {onRemove && (
          <Button variant="danger" className="-mr-2 min-h-11 px-3" onClick={onRemove} aria-label={`Remove ${form.name.trim() || title}`}>
            Remove
          </Button>
        )}
      </div>
      <div className="grid gap-4">
        <Field label="Name" placeholder="Oatmeal with banana" autoCapitalize="sentences" {...text("name")} />
        <div className="grid grid-cols-[1fr_1.4fr] items-start gap-3">
          <NumberField label="Amount" {...text("amount")} />
          <Segmented
            legend="Measured in"
            options={[{ value: "serving", label: "Servings" }, { value: "g", label: measure === "ml" ? "ml" : "Grams" }]}
            value={form.unit}
            onChange={(unit) => onChange(changeUnit(form, unit))}
          />
        </div>
        {form.note && <Notice>{form.note}</Notice>}
        {form.saved && form.servings && form.servings.length > 0 && (
          <div role="group" aria-label="Usual servings" className="flex flex-wrap gap-2">
            {form.servings.map(({ label, grams }) => (
              <button
                key={label + grams}
                type="button"
                aria-pressed={form.portion === grams}
                onClick={() => onChange(changeText(form, "amount", String(grams)))}
                className="min-h-11 rounded-full border border-control bg-surface px-4 text-left text-sm font-medium transition-colors duration-150 aria-pressed:border-accent aria-pressed:bg-accent aria-pressed:text-on-accent"
              >
                {label} ({grams} {measure})
              </button>
            ))}
          </div>
        )}
        {form.saved && <PortionButtons form={form} onChange={onChange} />}
        <NumberField
          label="Calories"
          suffix="kcal"
          hint={form.saved ? "Changing the amount updates these numbers." : "For the whole amount above."}
          {...text("kcal")}
        />
        <div className="grid grid-cols-3 items-start gap-3">
          <NumberField label={<><Dot color="bg-protein" />Protein</>} suffix="g" {...text("proteinG")} />
          <NumberField label={<><Dot color="bg-carbs" />Carbs</>} suffix="g" {...text("carbsG")} />
          <NumberField label={<><Dot color="bg-fat" />Fat</>} suffix="g" {...text("fatG")} />
        </div>
        <p className="-mt-2 text-sm text-muted">Leave protein, carbs or fat blank if you don't know them.</p>
        {form.saved && ["usda", "open_food_facts"].includes(form.saved.source) && (
          <p className="-mt-2 text-sm text-muted">Numbers from: {SOURCE_LABEL[form.saved.source]}.</p>
        )}
        {form.overridesCleared && <Notice>The numbers you typed were replaced because the amount changed.</Notice>}
        {warning && <Notice>{WARNING[warning]}</Notice>}
      </div>
    </section>
  );
}
