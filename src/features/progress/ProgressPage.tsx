import { useLiveQuery } from "dexie-react-hooks";
import { useState } from "react";
import { useTargets } from "../../app/useTargets";
import { useToday } from "../../app/useToday";
import { meals, profiles } from "../../data/repositories";
import { weightLog } from "../../data/tracking";
import { loggedDays, loggingStreak, spanFor, type Range } from "../../domain/progress";
import { Segmented } from "../../ui/fields";
import { Page, PageHeader } from "../../ui/page";
import { FoodSections } from "./FoodSections";
import { plural } from "./text";
import { WeightSection } from "./WeightSection";

async function load(range: Range, today: string) {
  const [weights, daysWithFood, profile] = await Promise.all([
    weightLog.all(),
    meals.loggedDays("0000-01-01", today),
    profiles.get(),
  ]);
  const firstDay = [weights[0]?.localDate, daysWithFood[0]].filter((day) => day !== undefined).sort()[0];
  const span = spanFor(range, today, firstDay);
  // The range travels with its data so a slow read never shows one range under another's name.
  return { range, span, weights, daysWithFood, units: profile?.units ?? "metric", eaten: await meals.between(span.from, span.to) };
}

function Streak({ daysWithFood, today }: { daysWithFood: string[]; today: string }) {
  const { days, includesToday } = loggingStreak(daysWithFood, today);
  return (
    <section aria-labelledby="streak-title">
      <h2 id="streak-title" className="text-lg font-bold">Logging streak</h2>
      {days > 0 ? (
        <p className="mt-1">
          <span className="text-3xl font-bold tracking-tight">{plural(days, "day")}</span>
          <span className="block text-muted">{includesToday ? "Counting today." : "Up to yesterday. Today still counts if you log something."}</span>
        </p>
      ) : (
        <p className="mt-1 text-muted">Counts the days in a row with food logged. It starts the next time you log.</p>
      )}
    </section>
  );
}

export function ProgressPage() {
  const today = useToday();
  const targets = useTargets();
  const [range, setRange] = useState<Range>("30");
  const loaded = useLiveQuery(() => load(range, today), [range, today]);

  return (
    <Page wide>
      <PageHeader title="Progress" back={{ to: "/", label: "Diary" }} />
      <div className="mb-8 lg:max-w-md">
        <Segmented
          legend="Time range"
          hideLegend
          options={[
            { value: "7", label: "7 days" },
            { value: "30", label: "30 days" },
            { value: "90", label: "90 days" },
            { value: "all", label: "All time" },
          ]}
          value={range}
          onChange={setRange}
        />
      </div>
      {loaded ? (
        <div className="grid gap-10 lg:grid-cols-2 lg:gap-12">
          <div className="grid min-w-0 content-start gap-10">
            <WeightSection all={loaded.weights} range={loaded.range} span={loaded.span} units={loaded.units} />
            <Streak daysWithFood={loaded.daysWithFood} today={loaded.span.to} />
          </div>
          <div className="grid min-w-0 content-start gap-10">
            <FoodSections days={loggedDays(loaded.eaten, targets, loaded.span)} range={loaded.range} span={loaded.span} />
          </div>
        </div>
      ) : (
        <p role="status" className="text-muted">Loading your history…</p>
      )}
    </Page>
  );
}
