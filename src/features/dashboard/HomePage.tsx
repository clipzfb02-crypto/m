import { useLiveQuery } from "dexie-react-hooks";
import { useEffect } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";
import { APP_NAME } from "../../app/config";
import { UpdateNotice } from "../../app/UpdateNotice";
import { useTargets } from "../../app/useTargets";
import { useToday } from "../../app/useToday";
import { meals } from "../../data/repositories";
import { isLocalDate, relativeDay } from "../../domain/dates";
import { targetsFor, totalOfMeals } from "../../domain/nutrition";
import { ButtonLink } from "../../ui/button";
import { Icon } from "../../ui/icons";
import { PhotoButton } from "../../ui/PhotoButton";
import { Page } from "../../ui/page";
import { handOver } from "../add/handoff";
import { BackupReminder } from "./BackupReminder";
import { DaySummary } from "./DaySummary";
import { MealList } from "./MealList";
import { WaterCard } from "./WaterCard";
import { WeekArrows, WeekStrip } from "./WeekStrip";

export function HomePage() {
  const today = useToday();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const requested = params.get("date");
  const day = isLocalDate(requested) && requested < today ? requested : today;
  const targets = targetsFor(useTargets(), day);
  // Keep the day with its meals so a slow read never shows one day's food under another.
  const loaded = useLiveQuery(async () => ({ day, meals: await meals.onDate(day) }), [day]);
  const logged = loaded?.day === day ? loaded.meals : undefined;

  useEffect(() => {
    document.title = APP_NAME;
  }, []);

  const selectDay = (next: string) => setParams(next === today ? {} : { date: next });
  const addLink = day === today ? "/meal/new" : `/meal/new?date=${day}`;
  if (!targets) return null;
  return (
    <Page wide>
      <header className="mb-2 flex items-center">
        <h1 className="flex-1 text-2xl font-bold tracking-tight">{relativeDay(day, today)}</h1>
        <WeekArrows selected={day} today={today} onSelect={selectDay} />
        <Link to="/progress" aria-label="Progress" className="grid size-11 place-items-center rounded-lg hover:bg-sunken">
          <Icon name="chart" />
        </Link>
        <Link to="/settings" aria-label="Settings" className="-mr-2 grid size-11 place-items-center rounded-lg hover:bg-sunken">
          <Icon name="sliders" />
        </Link>
      </header>
      <WeekStrip selected={day} today={today} onSelect={selectDay} />
      <div className="my-4 grid gap-3 empty:hidden">
        <UpdateNotice />
        <BackupReminder />
      </div>

      {logged && (
        <div className="grid gap-8 pb-24 lg:grid-cols-2 lg:gap-12">
          <DaySummary totals={totalOfMeals(logged)} targets={targets} />
          <div>
            {logged.length > 0 ? (
              <MealList meals={logged} />
            ) : (
              <div className="rounded-2xl border border-dashed border-control px-6 py-8 text-center">
                <h2 className="text-lg font-bold">Nothing logged yet</h2>
                <p className="mt-1 text-muted">Add what you ate and the totals will update.</p>
              </div>
            )}
            <div className="mt-8">
              <WaterCard localDate={day} />
            </div>
          </div>
        </div>
      )}

      <div className="pointer-events-none fixed inset-x-0 bottom-0 z-10 bg-linear-to-t from-bg from-60% to-transparent px-4 pt-6 pb-[calc(1rem+env(safe-area-inset-bottom))]">
        <div className="mx-auto flex max-w-md gap-2">
          <ButtonLink to={addLink} className="pointer-events-auto flex-1 shadow-lg">
            <Icon name="plus" className="size-5" />
            {logged?.length === 0 ? "Add your first meal" : "Add a meal"}
          </ButtonLink>
          <PhotoButton
            camera
            variant="primary"
            label="Take a photo of a meal"
            className="pointer-events-auto w-16 px-0! shadow-lg"
            onPhoto={(file) => void navigate(addLink, { state: { photo: handOver(file) } })}
          >
            <Icon name="camera" />
          </PhotoButton>
        </div>
      </div>
    </Page>
  );
}
