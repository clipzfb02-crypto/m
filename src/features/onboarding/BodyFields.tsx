import { useState } from "react";
import type { Units } from "../../domain/types";
import { cmToFeetInches, feetInchesToCm, kgToLb, lbToKg, parseNumber, toInput } from "../../domain/units";
import { NumberField, Segmented } from "../../ui/fields";

interface MeasureProps {
  units: Units;
  value: number | undefined;
  onChange: (value: number | undefined) => void;
  error: string | undefined;
}

export function UnitsToggle({ units, onChange }: { units: Units; onChange: (units: Units) => void }) {
  return (
    <Segmented
      legend="Units"
      hideLegend
      options={[{ value: "metric", label: "Metric (kg, cm)" }, { value: "imperial", label: "US (lb, ft)" }]}
      value={units}
      onChange={onChange}
    />
  );
}

/** Give these a key of the unit system so the text restarts when it changes. */
export function HeightField({ units, value, onChange, error }: MeasureProps) {
  const start = value === undefined ? undefined : cmToFeetInches(value);
  const [cm, setCm] = useState(toInput(value));
  const [feet, setFeet] = useState(toInput(start?.feet));
  const [inches, setInches] = useState(toInput(start?.inches));

  if (units === "metric") {
    return (
      <NumberField label="Height" suffix="cm" value={cm} error={error} onChange={(text) => {
        setCm(text);
        onChange(parseNumber(text));
      }} />
    );
  }
  const update = (nextFeet: string, nextInches: string) => {
    setFeet(nextFeet);
    setInches(nextInches);
    const f = parseNumber(nextFeet);
    const i = nextInches.trim() === "" ? 0 : parseNumber(nextInches);
    onChange(f === undefined || i === undefined || i >= 12 ? undefined : feetInchesToCm(f, i));
  };
  return (
    <div className="grid grid-cols-2 items-start gap-3">
      <NumberField label="Feet" suffix="ft" value={feet} error={error} onChange={(text) => update(text, inches)} />
      <NumberField label="Inches" suffix="in" value={inches} onChange={(text) => update(feet, text)} />
    </div>
  );
}

export function WeightField({ units, value, onChange, error }: MeasureProps) {
  const metric = units === "metric";
  const [text, setText] = useState(value === undefined ? "" : toInput(metric ? value : kgToLb(value)));
  return (
    <NumberField label="Weight" suffix={metric ? "kg" : "lb"} value={text} error={error} onChange={(next) => {
      setText(next);
      const parsed = parseNumber(next);
      onChange(parsed === undefined || metric ? parsed : lbToKg(parsed));
    }} />
  );
}
