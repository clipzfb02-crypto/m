import { useLiveQuery } from "dexie-react-hooks";
import { useState, type ReactNode } from "react";
import { useNavigate } from "react-router";
import { getTheme, setTheme, type Theme } from "../../app/theme";
import { useTargets } from "../../app/useTargets";
import { useToday } from "../../app/useToday";
import { drafts, preferences, profiles, weights } from "../../data/repositories";
import { targetsFor } from "../../domain/nutrition";
import type { Units } from "../../domain/types";
import { formatHeight, formatWeight, formatWhole } from "../../domain/units";
import { Button, ButtonLink } from "../../ui/button";
import { Segmented } from "../../ui/fields";
import { Page, PageHeader } from "../../ui/page";

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="mb-8">
      <h2 className="mb-2 text-lg font-bold">{title}</h2>
      {children}
    </section>
  );
}

function PhotosAndAi() {
  const saved = useLiveQuery(async () => ({
    keepPhotos: await preferences.keepPhotos(),
    consent: await preferences.consent(),
    hasCode: (await preferences.accessCode()) !== "",
  }));
  const [keep, setKeep] = useState<boolean>();
  if (!saved) return null;
  return (
    <Section title="Photos and AI">
      <label className="flex min-h-12 items-center gap-3">
        <input
          type="checkbox"
          className="size-5 accent-accent"
          checked={keep ?? saved.keepPhotos}
          onChange={(event) => {
            setKeep(event.target.checked);
            void preferences.setKeepPhotos(event.target.checked);
          }}
        />
        Keep meal photos on this device
      </label>
      <p className="mb-3 text-sm text-muted">
        {saved.consent
          ? `You allowed photos and descriptions to be sent to ${saved.consent} for estimates.`
          : "Nothing is sent to an AI service until you agree to it."}
      </p>
      <div className="grid gap-2">
        {saved.consent && <Button variant="secondary" onClick={() => void preferences.setConsent(null)}>Stop sending to {saved.consent}</Button>}
        {saved.hasCode && <Button variant="secondary" onClick={() => void preferences.setAccessCode("")}>Forget my access code</Button>}
      </div>
    </Section>
  );
}

export function SettingsPage() {
  const today = useToday();
  const navigate = useNavigate();
  const targets = targetsFor(useTargets(), today);
  const about = useLiveQuery(async () => ({ profile: await profiles.get(), weight: await weights.latest() }));
  const [theme, setThemeState] = useState<Theme>(getTheme);
  // Shown straight away, without waiting for the save.
  const [chosenUnits, setChosenUnits] = useState<Units>();
  if (!about || !targets) return null;
  const { weight } = about;
  const profile = about.profile && { ...about.profile, units: chosenUnits ?? about.profile.units };

  const recalculate = async () => {
    await drafts.clear();
    // The safety question is asked again because its answer is never kept.
    if (profile) await drafts.update({ ...profile, rateKgPerWeek: profile.rateKgPerWeek || undefined, weightKg: weight?.kg });
    void navigate("/welcome/goal");
  };

  return (
    <Page>
      <PageHeader title="Settings" back={{ to: "/", label: "Diary" }} />

      <Section title="Daily targets">
        <p className="mb-3 tabular-nums">
          <span className="font-semibold">{formatWhole(targets.kcal)} kcal</span>
          <span className="block text-muted">
            {formatWhole(targets.proteinG)}g protein · {formatWhole(targets.carbsG)}g carbs · {formatWhole(targets.fatG)}g fat
          </span>
          <span className="block text-sm text-muted">{targets.isCustom ? "Set by you" : "Calculated from your answers"}</span>
        </p>
        <div className="grid gap-2">
          <ButtonLink variant="secondary" to="/settings/targets">Edit targets</ButtonLink>
          <Button variant="secondary" onClick={() => void recalculate()}>
            {profile ? "Recalculate my plan" : "Calculate a plan for me"}
          </Button>
        </div>
      </Section>

      {profile && (
        <Section title="Units">
          <Segmented
            legend="Units"
            hideLegend
            options={[{ value: "metric", label: "Metric" }, { value: "imperial", label: "US" }]}
            value={profile.units}
            onChange={(units) => {
              setChosenUnits(units);
              void profiles.save({ ...profile, units });
            }}
          />
          <p className="mt-2 text-sm text-muted">
            Your plan uses {formatHeight(profile.heightCm, profile.units)}
            {weight && ` and ${formatWeight(weight.kg, profile.units)}`}.
          </p>
        </Section>
      )}

      <Section title="Appearance">
        <Segmented
          legend="Appearance"
          hideLegend
          options={[{ value: "system", label: "Match device" }, { value: "light", label: "Light" }, { value: "dark", label: "Dark" }]}
          value={theme}
          onChange={(next) => {
            setTheme(next);
            setThemeState(next);
          }}
        />
      </Section>

      <PhotosAndAi />

      <Section title="Your data">
        <p className="text-muted">
          Your diary is stored only in this browser. Photos and descriptions leave it only when you ask for an estimate. Food searches and barcode numbers go to public food databases. Clearing
          your browser data deletes the diary, and this version can't make a backup yet.
        </p>
      </Section>

      <p className="text-sm text-muted">
        Targets are estimates, not medical advice. Never use this app to work out insulin doses.
      </p>
    </Page>
  );
}
