import { checkNutrients, itemNutrients } from "../../domain/nutrition";
import { formatWhole } from "../../domain/units";
import { Icon } from "../../ui/icons";
import { choosePortion, portionOf, PORTIONS, type FoodForm } from "./form";
import { WARNING } from "./FoodCard";

const CONFIDENCE = { high: "Clear", medium: "Fairly sure", low: "Not sure about this one" };
const PORTION_LABEL: Record<(typeof PORTIONS)[number], string> = { 0.5: "½", 1: "1", 1.5: "1½", 2: "2" };

export function PortionButtons({ form, onChange }: { form: FoodForm; onChange: (form: FoodForm) => void }) {
  const chosen = portionOf(form);
  return (
    <div role="group" aria-label={`Portion of ${form.name}`} className="grid grid-cols-4 gap-2">
      {PORTIONS.map((share) => (
        <button
          key={share}
          type="button"
          aria-pressed={chosen === share}
          aria-label={`${PORTION_LABEL[share]} ${share > 1 ? "portions" : "portion"}`}
          onClick={() => onChange(choosePortion(form, share))}
          className="min-h-11 rounded-lg bg-sunken font-semibold tabular-nums transition-colors duration-150 hover:bg-accent-soft aria-pressed:bg-accent aria-pressed:text-on-accent"
        >
          {PORTION_LABEL[share]}
        </button>
      ))}
    </div>
  );
}

interface Props {
  form: FoodForm;
  onChange: (form: FoodForm) => void;
  onOpen: () => void;
}

/** One food at a glance: change the portion here, or open it to edit everything. */
export function FoodRow({ form, onChange, onOpen }: Props) {
  if (!form.saved) return null;
  const item = form.saved;
  const nutrients = itemNutrients(item);
  const warning = checkNutrients(nutrients, item.unit === "g" ? item.amount : undefined);
  const amount = item.unit === "g" ? `${form.amount} g` : `${form.amount} ${item.amount === 1 ? "serving" : "servings"}`;
  return (
    <section aria-label={form.name} className="rounded-2xl border border-line bg-surface p-4">
      <button type="button" onClick={onOpen} className="-m-2 mb-1 flex w-[calc(100%+1rem)] items-start justify-between gap-4 rounded-xl p-2 text-left hover:bg-sunken">
        <span className="min-w-0">
          <span className="block font-semibold break-words">
            {form.name} <Icon name="pencil" className="mb-0.5 inline size-4 text-muted" />
            <span className="sr-only">, edit</span>
          </span>
          <span className="block text-sm text-muted tabular-nums">
            {amount}
            {item.confidence && ` · ${CONFIDENCE[item.confidence]}`}
          </span>
        </span>
        <span className="shrink-0 text-right tabular-nums">
          <span className="block text-lg leading-6 font-bold">{formatWhole(nutrients.kcal)}</span>
          <span className="block text-xs text-muted">kcal</span>
        </span>
      </button>
      <PortionButtons form={form} onChange={onChange} />
      {form.assumptions && form.assumptions.length > 0 && (
        <p className="mt-3 text-sm text-muted">{form.assumptions.join(". ")}</p>
      )}
      {form.overridesCleared && <p className="mt-2 text-sm">The numbers you typed were replaced because the amount changed.</p>}
      {warning && <p className="mt-2 text-sm">{WARNING[warning]}</p>}
    </section>
  );
}
