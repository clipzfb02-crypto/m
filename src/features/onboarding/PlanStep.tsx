import { useState } from "react";
import type { Draft, savePlan } from "../../data/repositories";
import { ageOn } from "../../domain/dates";
import { ACTIVITY_FACTOR, createPlan, KCAL_FLOOR, type PlanProblem } from "../../domain/energy";
import { profileSchema, type Profile, type TargetValues } from "../../domain/types";
import { formatWhole } from "../../domain/units";
import { Button, ButtonLink } from "../../ui/button";
import { Segmented } from "../../ui/fields";
import { Notice } from "../../ui/page";
import { TargetsForm } from "./TargetsForm";

const PROBLEM: Record<PlanProblem, { text: string; retry?: { to: string; label: string } }> = {
  under_18: {
    text: "Automatic targets are only for adults. Growing bodies need advice from a doctor or dietitian. If they've given you targets, you can enter them here.",
  },
  needs_advice: {
    text: "A general formula isn't right for your situation, so the app won't suggest a target. A doctor or dietitian can, and you can enter their targets here.",
  },
  underweight: {
    text: "Your weight is already below the healthy range for your height, so the app won't plan weight loss. If you're worried about your weight, please talk to a doctor.",
    retry: { to: "/welcome/goal", label: "Choose a different goal" },
  },
  too_low_for_macros: {
    text: "These calories are too low to fit enough protein and fat. Choose a slower pace.",
    retry: { to: "/welcome/rate", label: "Choose a slower pace" },
  },
};

const Row = ({ label, value }: { label: string; value: string }) => (
  <div className="flex justify-between gap-4 py-2">
    <dt className="text-muted">{label}</dt>
    <dd className="text-right font-semibold tabular-nums">{value}</dd>
  </div>
);

interface Props {
  draft: Draft;
  today: string;
  onChange: (patch: Draft) => void;
  onSave: typeof savePlan;
}

export function PlanStep({ draft, today, onChange, onSave }: Props) {
  const [editing, setEditing] = useState(false);
  const [failed, setFailed] = useState(false);
  const { weightKg, needsProfessionalAdvice = false } = draft;
  const profile: Profile = profileSchema.parse({
    ...draft,
    rateKgPerWeek: draft.goal === "maintain" ? 0 : draft.rateKgPerWeek,
    proteinPerKg: draft.proteinPerKg ?? 1.6,
    units: draft.units ?? "metric",
  });
  if (weightKg === undefined) return null;

  const result = createPlan({ ...profile, weightKg, needsProfessionalAdvice, age: ageOn(profile.birthDate, today) });
  const finish = ({ kcal, proteinG, carbsG, fatG }: TargetValues, isCustom: boolean) =>
    onSave({ targets: { effectiveFrom: today, kcal, proteinG, carbsG, fatG, isCustom }, profile, weightKg });

  if ("problem" in result) {
    const { text, retry } = PROBLEM[result.problem];
    return (
      <div className="grid gap-6">
        <p>{text}</p>
        {retry && <ButtonLink to={retry.to}>{retry.label}</ButtonLink>}
        <TargetsForm submitLabel="Use these targets" onSubmit={(values) => finish(values, true)} />
      </div>
    );
  }

  const { plan } = result;
  if (editing) {
    return (
      <div className="grid gap-2">
        <TargetsForm initial={plan} submitLabel="Use these targets" onSubmit={(values) => finish(values, true)} />
        <Button variant="quiet" onClick={() => setEditing(false)}>Back to the suggested plan</Button>
      </div>
    );
  }

  return (
    <div className="grid gap-5">
      <div className="rounded-2xl border border-line bg-surface p-5">
        <p className="text-center">
          <span className="block text-6xl leading-none font-bold tracking-tighter tabular-nums">{formatWhole(plan.kcal)}</span>
          <span className="mt-2 block font-medium">calories a day</span>
        </p>
        <dl className="mt-5 grid grid-cols-3 border-t border-line pt-4 text-center">
          {([["Protein", plan.proteinG, "text-protein"], ["Carbs", plan.carbsG, "text-carbs"], ["Fat", plan.fatG, "text-fat"]] as const).map(
            ([label, grams, color]) => (
              <div key={label}>
                <dt className="text-sm text-muted">{label}</dt>
                <dd className={`text-xl font-bold tabular-nums ${color}`}>{grams}g</dd>
              </div>
            ),
          )}
        </dl>
      </div>

      {plan.floored && (
        <Notice>
          {plan.change < 0 ? "Your chosen pace" : "The formula"} works out at {formatWhole(plan.requestedKcal)} kcal. The app
          won't suggest less than {formatWhole(KCAL_FLOOR[profile.formulaSex])}
          {plan.change < 0 ? ", so progress will be slower than you chose." : "."}
        </Notice>
      )}
      {plan.rateLimited && <Notice>Your pace was reduced to a safer 1% of body weight a week.</Notice>}
      {plan.macrosReduced && <Notice>Protein or fat was lowered so the macros fit within these calories.</Notice>}

      <details className="rounded-xl border border-line bg-surface px-4">
        <summary className="min-h-12 py-3 font-semibold">How this was calculated</summary>
        <dl className="divide-y divide-line border-t border-line text-sm">
          <Row label="Energy used at rest" value={`${formatWhole(plan.resting)} kcal`} />
          <Row label={`With activity (× ${ACTIVITY_FACTOR[profile.activity]})`} value={`${formatWhole(plan.daily)} kcal`} />
          <Row label="Change for your goal" value={`${plan.change > 0 ? "+" : plan.change < 0 ? "−" : ""}${formatWhole(Math.abs(plan.change))} kcal`} />
          <Row label="Your target" value={`${formatWhole(plan.kcal)} kcal`} />
        </dl>
        <p className="border-t border-line py-3 text-sm text-muted">
          Uses the Mifflin-St Jeor formula and about 7,700 kcal per kg of body weight. Real results vary from person to person.
        </p>
      </details>

      <Segmented
        legend="Protein for each kg you weigh"
        options={["1.2", "1.6", "2", "2.2"].map((value) => ({ value, label: `${value} g` }))}
        value={String(profile.proteinPerKg)}
        onChange={(value) => onChange({ proteinPerKg: Number(value) })}
      />

      <p className="text-sm text-muted">
        This is an estimate, not medical advice. Never use this app to work out insulin doses.
      </p>
      {failed && <p role="alert" className="font-medium text-danger">Your plan couldn't be saved. Try again.</p>}
      <div className="grid gap-2">
        <Button onClick={() => { finish(plan, false).catch(() => setFailed(true)); }}>Use this plan</Button>
        <Button variant="quiet" onClick={() => setEditing(true)}>Change the numbers</Button>
      </div>
    </div>
  );
}
