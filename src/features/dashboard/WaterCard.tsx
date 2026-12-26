import { useLiveQuery } from "dexie-react-hooks";
import { useRef, useState } from "react";
import { profiles } from "../../data/repositories";
import { nextWater, totalWater, water } from "../../data/tracking";
import type { WaterEntry } from "../../domain/types";
import { formatWhole } from "../../domain/units";
import { Button } from "../../ui/button";
import { useToast } from "../../ui/toast";

const ML_PER_FL_OZ = 29.5735295625;
const MEASURES = {
  metric: { unit: "ml", ml: 1, amounts: [250, 500] },
  imperial: { unit: "fl oz", ml: ML_PER_FL_OZ, amounts: [8, 16] },
};

export function WaterCard({ localDate }: { localDate: string }) {
  const showToast = useToast();
  // Keep the day with its entries so a slow read never shows one day's water under another.
  const loaded = useLiveQuery(
    async () => ({ localDate, entries: await water.onDate(localDate), units: (await profiles.get())?.units }),
    [localDate],
  );
  // Taps are shown from here at once. Matching by id means it never matters when storage catches up.
  const [added, setAdded] = useState<WaterEntry[]>([]);
  const [removed, setRemoved] = useState<ReadonlySet<string>>(new Set());
  // Two taps can land before the screen updates, so the newest entry is also kept here.
  const newest = useRef<WaterEntry[]>([]);
  const saving = useRef<Promise<unknown>>(Promise.resolve());

  const ready = loaded?.localDate === localDate;
  const stored = ready ? loaded.entries : [];
  const storedIds = new Set(stored.map(({ id }) => id));
  const entries = [...stored, ...added.filter((entry) => entry.localDate === localDate && !storedIds.has(entry.id))]
    .filter(({ id }) => !removed.has(id))
    .sort((a, b) => a.id.localeCompare(b.id));
  const last = entries.at(-1);
  const measure = MEASURES[loaded?.units ?? "metric"];
  const show = (ml: number) => `${formatWhole(ml / measure.ml)} ${measure.unit}`;

  // One at a time, so an undo can't reach storage before the entry it removes.
  const store = (work: () => Promise<void>, revert: () => void) => {
    saving.current = saving.current.then(work).catch(() => {
      revert();
      showToast({ message: "That change to your water couldn't be saved." });
    });
  };
  const add = (ml: number) => {
    const entry = nextWater([...entries, ...newest.current], localDate, ml);
    newest.current = [entry];
    setAdded((all) => [...all, entry]);
    store(() => water.save(entry), () => setAdded((all) => all.filter(({ id }) => id !== entry.id)));
  };
  const undo = ({ id }: WaterEntry) => {
    setRemoved((all) => new Set([...all, id]));
    store(() => water.remove(id), () => setRemoved((all) => new Set([...all].filter((other) => other !== id))));
  };

  return (
    <section aria-labelledby="water-title" className="rounded-2xl border border-line bg-surface p-4">
      <div className="mb-3 flex min-h-11 items-center justify-between gap-2">
        <h2 id="water-title" className="text-lg font-bold">Water</h2>
        <p aria-live="polite" className="text-lg font-bold tabular-nums">{ready && show(totalWater(entries))}</p>
      </div>
      <div className="grid grid-cols-[1fr_1fr_auto] gap-2">
        {measure.amounts.map((amount) => (
          <Button
            key={amount}
            variant="secondary"
            className="px-1! text-sm whitespace-nowrap tabular-nums"
            disabled={!ready}
            onClick={() => add(amount * measure.ml)}
          >
            +{amount} {measure.unit}
          </Button>
        ))}
        <Button
          variant="quiet"
          className="px-3! text-sm"
          disabled={!last}
          aria-label={last ? `Undo last ${show(last.ml)} of water` : "Undo water"}
          onClick={() => last && undo(last)}
        >
          Undo
        </Button>
      </div>
    </section>
  );
}
