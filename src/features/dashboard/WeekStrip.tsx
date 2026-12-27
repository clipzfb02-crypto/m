import { useLiveQuery } from "dexie-react-hooks";
import { meals } from "../../data/repositories";
import { addDays, formatDay, weekOf } from "../../domain/dates";
import { Icon } from "../../ui/icons";

interface Props {
  selected: string;
  today: string;
  onSelect: (localDate: string) => void;
}

const arrow = "grid size-11 place-items-center rounded-lg hover:bg-sunken disabled:opacity-30";

export function WeekArrows({ selected, today, onSelect }: Props) {
  const nextWeek = addDays(selected, 7);
  return (
    <>
      <button type="button" className={arrow} aria-label="Previous week" onClick={() => onSelect(addDays(selected, -7))}>
        <Icon name="left" className="size-5" />
      </button>
      <button
        type="button"
        className={arrow}
        aria-label="Next week"
        disabled={weekOf(selected).includes(today)}
        onClick={() => onSelect(nextWeek > today ? today : nextWeek)}
      >
        <Icon name="right" className="size-5" />
      </button>
    </>
  );
}

export function WeekStrip({ selected, today, onSelect }: Props) {
  const days = weekOf(selected);
  const from = days[0] ?? selected;
  const logged = useLiveQuery(() => meals.loggedDays(from, addDays(from, 6)), [from]);

  return (
    <nav aria-label="Choose a day" className="mb-4">
      <ul className="grid grid-cols-7 gap-1">
        {days.map((day) => {
          const hasFood = logged?.includes(day) ?? false;
          return (
            <li key={day}>
              <button
                type="button"
                disabled={day > today}
                aria-current={day === selected ? "date" : undefined}
                onClick={() => onSelect(day)}
                className="flex min-h-16 w-full flex-col items-center justify-center rounded-xl transition-colors duration-150 hover:bg-sunken disabled:opacity-40 disabled:hover:bg-transparent aria-[current]:bg-accent aria-[current]:text-on-accent"
              >
                <span className="text-xs">{formatDay(day, { weekday: "short" })} </span>
                <span className={`font-semibold tabular-nums ${day === today ? "underline decoration-2 underline-offset-4" : ""}`}>
                  {Number(day.slice(8))}
                </span>
                <span className="sr-only">
                  {` ${formatDay(day, { month: "long" })}${day === today ? ", today" : ""}${hasFood ? ", has food logged" : ""}`}
                </span>
                <span className={`mt-1 size-1.5 rounded-full ${hasFood ? "bg-current" : ""}`} />
              </button>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
