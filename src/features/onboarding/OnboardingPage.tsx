import { useLiveQuery } from "dexie-react-hooks";
import { useState } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router";
import { useTargets } from "../../app/useTargets";
import { useToday } from "../../app/useToday";
import { drafts, savePlan, type Draft } from "../../data/repositories";
import type { Profile } from "../../domain/types";
import { Button } from "../../ui/button";
import { Choices, Field } from "../../ui/fields";
import { Icon } from "../../ui/icons";
import { Page, PageHeader } from "../../ui/page";
import { InstallHelp } from "../settings/InstallHelp";
import { RestoreBackup } from "../settings/RestoreBackup";
import { HeightField, UnitsToggle, WeightField } from "./BodyFields";
import { PlanStep } from "./PlanStep";
import { rateOptions, stepError, stepsFor, type Step } from "./steps";
import { TargetsForm } from "./TargetsForm";

const TITLE: Record<Step, string> = {
  goal: "What's your goal?",
  "birth-date": "When were you born?",
  sex: "Which formula should we use?",
  height: "How tall are you?",
  weight: "What do you weigh now?",
  activity: "How active are you?",
  rate: "How fast?",
  safety: "Do any of these apply to you?",
  plan: "Your daily plan",
};

const INTRO: Partial<Record<Step, string>> = {
  goal: "A few questions work out your daily calories. Your answers stay on this device.",
  "birth-date": "Age changes how much energy your body uses.",
  sex: "The calorie formula has two versions, based on average body composition. Pick the one that fits your body best.",
  activity: "Think about a normal week, including work.",
  rate: "Slower is usually easier to keep up. This is an estimate, and real change varies.",
};

const ACTIVITY: { value: Profile["activity"]; label: string; detail: string }[] = [
  { value: "sedentary", label: "Mostly sitting", detail: "Desk work, little or no exercise" },
  { value: "light", label: "Lightly active", detail: "Easy exercise or long walks 1 to 3 days a week" },
  { value: "moderate", label: "Moderately active", detail: "Proper workouts 3 to 5 days a week" },
  { value: "very", label: "Very active", detail: "Hard exercise 6 or 7 days a week" },
  { value: "extra", label: "Extremely active", detail: "Physical job plus hard training" },
];

export function OnboardingPage() {
  const { step } = useParams();
  const saved = useLiveQuery(drafts.get);
  if (!saved) return null;
  if (step === "own-targets") return <OwnTargets />;
  return <Questions step={step} saved={saved} />;
}

function Questions({ step: requested, saved }: { step: string | undefined; saved: Draft }) {
  const today = useToday();
  const navigate = useNavigate();
  const isFirstTime = useTargets().length === 0;
  // Answers live here while the questions are open. The stored copy is only for coming back later.
  const [draft, setDraft] = useState(saved);
  const [errorStep, setErrorStep] = useState<Step>();

  const steps = stepsFor(draft);
  const index = steps.findIndex((s) => s === requested);
  const step = steps[index];
  // A bookmarked or reloaded later step goes back to the first unanswered question.
  const firstGap = steps.find((s) => stepError(s, draft, today) !== undefined);
  if (!step) return <Navigate to="/welcome/goal" replace />;
  if (firstGap && steps.indexOf(firstGap) < index) return <Navigate to={`/welcome/${firstGap}`} replace />;

  const problem = stepError(step, draft, today);
  const error = errorStep === step ? problem : undefined;
  const units = draft.units ?? "metric";
  const update = (patch: Draft) => {
    setDraft({ ...draft, ...patch });
    void drafts.update(patch);
  };
  const next = () => {
    if (problem) setErrorStep(step);
    else void navigate(`/welcome/${steps[index + 1] ?? "plan"}`);
  };
  const previous = steps[index - 1];

  return (
    <Page>
      <div className="mb-6 flex min-h-11 items-center gap-3">
        {previous ? (
          <Link to={`/welcome/${previous}`} aria-label="Back" className="-ml-2 grid size-11 place-items-center rounded-lg hover:bg-sunken">
            <Icon name="left" />
          </Link>
        ) : (
          !isFirstTime && (
            <Link to="/settings" aria-label="Cancel" className="-ml-2 grid size-11 place-items-center rounded-lg hover:bg-sunken">
              <Icon name="close" />
            </Link>
          )
        )}
        <div
          role="progressbar"
          aria-label="Setup progress"
          aria-valuemin={1}
          aria-valuemax={steps.length}
          aria-valuenow={index + 1}
          aria-valuetext={`Step ${index + 1} of ${steps.length}`}
          className="h-2 flex-1 overflow-hidden rounded-full bg-sunken"
        >
          <div className="h-full rounded-full bg-accent" style={{ width: `${((index + 1) / steps.length) * 100}%` }} />
        </div>
      </div>

      <PageHeader title={TITLE[step]} />
      {INTRO[step] && <p className="-mt-3 mb-6 text-muted">{INTRO[step]}</p>}

      {step === "plan" ? (
        <PlanStep
          draft={draft}
          today={today}
          onChange={update}
          onSave={async (plan) => {
            await savePlan(plan);
            void navigate("/", { replace: true });
          }}
        />
      ) : (
        <form
          key={step}
          noValidate
          className="grid gap-6"
          onSubmit={(event) => {
            event.preventDefault();
            next();
          }}
        >
          {step === "goal" && (
            <Choices legend={TITLE.goal} hideLegend error={error} value={draft.goal}
              options={[
                { value: "lose", label: "Lose weight" },
                { value: "maintain", label: "Stay the same" },
                { value: "gain", label: "Gain weight" },
              ]}
              // A pace that suits one goal may not suit another, so ask again.
              onChange={(goal) => update(goal === draft.goal ? {} : { goal, rateKgPerWeek: undefined })} />
          )}
          {step === "birth-date" && (
            <Field label="Date of birth" type="date" min="1900-01-01" max={today} error={error}
              value={draft.birthDate ?? ""} onChange={(value) => update({ birthDate: value || undefined })} />
          )}
          {step === "sex" && (
            <Choices legend={TITLE.sex} hideLegend error={error} value={draft.formulaSex}
              options={[{ value: "female", label: "Female" }, { value: "male", label: "Male" }]}
              onChange={(formulaSex) => update({ formulaSex })} />
          )}
          {step === "height" && (
            <>
              <UnitsToggle units={units} onChange={(value) => update({ units: value })} />
              <HeightField key={units} units={units} value={draft.heightCm} error={error}
                onChange={(cm) => update({ heightCm: cm && cm >= 100 && cm <= 250 ? cm : undefined })} />
            </>
          )}
          {step === "weight" && (
            <>
              <UnitsToggle units={units} onChange={(value) => update({ units: value })} />
              <WeightField key={units} units={units} value={draft.weightKg} error={error}
                onChange={(kg) => update({ weightKg: kg && kg >= 30 && kg <= 350 ? kg : undefined, rateKgPerWeek: undefined })} />
            </>
          )}
          {step === "activity" && (
            <Choices legend={TITLE.activity} hideLegend error={error} value={draft.activity} options={ACTIVITY}
              onChange={(activity) => update({ activity })} />
          )}
          {step === "rate" && draft.goal && draft.weightKg && (
            <Choices legend={TITLE.rate} hideLegend error={error}
              value={draft.rateKgPerWeek === undefined ? undefined : draft.rateKgPerWeek.toFixed(4)}
              options={rateOptions(draft.goal, draft.weightKg, units).map(({ kg, label }) => ({
                value: kg.toFixed(4),
                label: `${draft.goal === "lose" ? "Lose" : "Gain"} ${label}`,
              }))}
              onChange={(value) => update({ rateKgPerWeek: Number(value) })} />
          )}
          {step === "safety" && (
            <>
              <ul className="list-disc space-y-1 pl-5">
                <li>Pregnant or breastfeeding</li>
                <li>Have, or have had, an eating disorder</li>
                <li>A health condition that affects what you should eat</li>
              </ul>
              <Choices legend={TITLE.safety} hideLegend error={error}
                value={draft.needsProfessionalAdvice === undefined ? undefined : draft.needsProfessionalAdvice ? "yes" : "no"}
                options={[
                  { value: "no", label: "None of these" },
                  { value: "yes", label: "One or more, or I'd rather not say" },
                ]}
                onChange={(value) => update({ needsProfessionalAdvice: value === "yes" })} />
              <p className="text-sm text-muted">This answer is deleted once setup is finished.</p>
            </>
          )}
          <Button type="submit">Continue</Button>
        </form>
      )}
      {isFirstTime && step !== "plan" && (
        <Link to="/welcome/own-targets" className="mt-3 flex min-h-12 items-center justify-center rounded-xl px-4 text-center font-semibold text-accent hover:bg-accent-soft">
          Skip and enter my own targets
        </Link>
      )}
      {isFirstTime && step === "goal" && <InstallHelp />}
      {isFirstTime && step === "goal" && (
        <details className="mt-3">
          <summary className="flex min-h-12 cursor-pointer items-center justify-center rounded-xl px-4 font-semibold text-accent hover:bg-accent-soft">
            Restore a backup
          </summary>
          <div className="mt-2">
            <RestoreBackup onRestored={() => void navigate("/", { replace: true })} />
          </div>
        </details>
      )}
    </Page>
  );
}

function OwnTargets() {
  const today = useToday();
  const navigate = useNavigate();
  return (
    <Page>
      <PageHeader title="Set your own targets" back={{ to: "/welcome/goal", label: "Back to questions" }} />
      <TargetsForm
        submitLabel="Start my diary"
        onSubmit={async (values) => {
          await savePlan({ targets: { ...values, effectiveFrom: today, isCustom: true } });
          void navigate("/", { replace: true });
        }}
      />
    </Page>
  );
}
