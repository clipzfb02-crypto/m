import { useId, type InputHTMLAttributes, type ReactNode } from "react";

const control =
  "min-h-12 w-full min-w-0 rounded-xl border bg-surface px-3 text-base text-ink tabular-nums placeholder:text-muted";

interface FieldProps extends Omit<InputHTMLAttributes<HTMLInputElement>, "onChange" | "value"> {
  label: ReactNode;
  value: string;
  onChange: (value: string) => void;
  suffix?: string;
  hint?: string;
  error?: string | undefined;
}

export function Field({ label, value, onChange, suffix, hint, error, className = "", ...input }: FieldProps) {
  const id = useId();
  const describedBy = [error && `${id}-error`, hint && `${id}-hint`].filter(Boolean).join(" ");
  return (
    <div className={`min-w-0 ${className}`}>
      <label htmlFor={id} className="mb-1 block text-sm font-medium">
        {label}
      </label>
      <div className="relative">
        <input
          id={id}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy || undefined}
          autoComplete="off"
          className={`${control} ${error ? "border-danger" : "border-control"} ${suffix ? (suffix.length === 1 ? "pr-7" : "pr-13") : ""}`}
          {...input}
        />
        {suffix && (
          <span aria-hidden="true" className="pointer-events-none absolute inset-y-0 right-3 flex items-center text-sm text-muted">
            {suffix}
          </span>
        )}
      </div>
      {error && <p id={`${id}-error`} className="mt-1 text-sm font-medium text-danger">{error}</p>}
      {hint && <p id={`${id}-hint`} className="mt-1 text-sm text-muted">{hint}</p>}
    </div>
  );
}

export function NumberField(props: FieldProps) {
  return <Field inputMode="decimal" {...props} />;
}

interface Choice<T extends string> {
  value: T;
  label: string;
  detail?: string;
}

interface ChoicesProps<T extends string> {
  legend: string;
  hideLegend?: boolean;
  options: readonly Choice<T>[];
  value: T | undefined;
  onChange: (value: T) => void;
  error?: string | undefined;
}

/** Large stacked radio cards, for one decision per screen. */
export function Choices<T extends string>({ legend, hideLegend, options, value, onChange, error }: ChoicesProps<T>) {
  const name = useId();
  return (
    <fieldset aria-describedby={error ? `${name}-error` : undefined}>
      <legend className={hideLegend ? "sr-only" : "mb-2 text-sm font-medium"}>{legend}</legend>
      <div className="grid gap-3">
        {options.map((option) => (
          <label
            key={option.value}
            className="flex min-h-14 items-center gap-3 rounded-xl border border-control bg-surface px-4 py-3 transition-colors duration-150 has-checked:border-accent has-checked:bg-accent-soft has-focus-visible:outline-3 has-focus-visible:outline-offset-2 has-focus-visible:outline-accent"
          >
            <input
              type="radio"
              name={name}
              value={option.value}
              checked={value === option.value}
              onChange={() => onChange(option.value)}
              className="size-5 shrink-0 accent-accent outline-none"
            />
            <span>
              <span className="block font-semibold">{option.label}</span>
              {option.detail && <span className="block text-sm text-muted">{option.detail}</span>}
            </span>
          </label>
        ))}
      </div>
      {error && <p id={`${name}-error`} role="alert" className="mt-2 text-sm font-medium text-danger">{error}</p>}
    </fieldset>
  );
}

/** Compact radio group for short options. */
export function Segmented<T extends string>({ legend, hideLegend, options, value, onChange }: ChoicesProps<T>) {
  const name = useId();
  return (
    <fieldset className="min-w-0">
      <legend className={hideLegend ? "sr-only" : "mb-1 text-sm font-medium"}>{legend}</legend>
      <div className="flex rounded-xl bg-sunken p-1">
        {options.map((option) => (
          <label
            key={option.value}
            className="flex min-h-11 min-w-0 flex-1 items-center justify-center rounded-lg px-1 text-center text-sm font-medium transition-colors duration-150 has-checked:bg-raised has-checked:font-semibold has-checked:text-accent has-checked:shadow-sm has-focus-visible:outline-3 has-focus-visible:outline-accent"
          >
            <input
              type="radio"
              name={name}
              value={option.value}
              checked={value === option.value}
              onChange={() => onChange(option.value)}
              className="sr-only"
            />
            {option.label}
          </label>
        ))}
      </div>
    </fieldset>
  );
}
