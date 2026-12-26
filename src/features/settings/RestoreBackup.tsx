import { useEffect, useRef, useState } from "react";
import { readBackup, restoreBackup, type Backup, type BackupSummary, type RestoreMode } from "../../data/backup";
import { toLocalDate } from "../../domain/dates";
import { formatWhole } from "../../domain/units";
import { Button } from "../../ui/button";
import { Choices } from "../../ui/fields";
import { useToast } from "../../ui/toast";
import { longDate } from "./exports";

const MODES = [
  { value: "merge", label: "Merge", detail: "Adds what is missing here. Weights and targets already here stay, and the newer copy of a meal is kept." },
  { value: "replace", label: "Replace", detail: "Deletes the diary on this device first. This can't be undone." },
] as const;

const count = (n: number, one: string, many: string) => (n === 0 ? [] : [`${formatWhole(n)} ${n === 1 ? one : many}`]);

function describe(summary: BackupSummary): string {
  const parts = [
    ...count(summary.meals, "meal", "meals"),
    ...count(summary.weights, "weight", "weights"),
    ...count(summary.water, "water entry", "water entries"),
    ...count(summary.savedMeals, "saved meal", "saved meals"),
    ...count(summary.photos, "photo", "photos"),
  ];
  return parts.length > 0 ? new Intl.ListFormat("en-US").format(parts) : "Targets only, no meals";
}

/** Also works during setup, for someone moving to a new device. */
export function RestoreBackup({ onRestored }: { onRestored?: () => void }) {
  const toast = useToast();
  const input = useRef<HTMLInputElement>(null);
  const [reading, setReading] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const [found, setFound] = useState<{ backup: Backup; summary: BackupSummary } | null>(null);

  const choose = async (file: File | undefined) => {
    if (!file) return;
    setProblem(null);
    setFound(null);
    setReading(true);
    const result = await readBackup(file);
    setReading(false);
    if (result.ok) setFound(result);
    else setProblem(`${result.message} Nothing was changed.`);
  };

  return (
    <div>
      <input
        ref={input}
        type="file"
        accept=".json,application/json"
        aria-label="Backup file"
        hidden
        onChange={(event) => {
          void choose(event.target.files?.[0]);
          // So choosing the same file again is noticed.
          event.target.value = "";
        }}
      />
      {found ? (
        <Confirm
          {...found}
          onClose={() => setFound(null)}
          onDone={() => {
            setFound(null);
            toast({ message: "Backup restored" });
            onRestored?.();
          }}
        />
      ) : (
        <Button variant="secondary" className="w-full" disabled={reading} onClick={() => input.current?.click()}>
          {reading ? "Checking the file…" : "Choose a backup file"}
        </Button>
      )}
      <p role="alert" className="text-sm font-medium text-danger not-empty:mt-2">{problem}</p>
    </div>
  );
}

interface ConfirmProps {
  backup: Backup;
  summary: BackupSummary;
  onClose: () => void;
  onDone: () => void;
}

function Confirm({ backup, summary, onClose, onDone }: ConfirmProps) {
  const heading = useRef<HTMLHeadingElement>(null);
  const [mode, setMode] = useState<RestoreMode>("merge");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  useEffect(() => heading.current?.focus(), []);

  const restore = async () => {
    if (busy) return;
    setBusy(true);
    setProblem(null);
    try {
      await restoreBackup(backup, mode);
      onDone();
    } catch (error) {
      const isFull = error instanceof Error && /quota/i.test(`${error.name} ${error.message}`);
      setProblem(
        isFull
          ? "There isn't enough storage on this device. Nothing was changed."
          : "The backup couldn't be restored. Nothing was changed.",
      );
      setBusy(false);
    }
  };

  const { days } = summary;
  return (
    <div className="rounded-2xl border border-line bg-surface p-4">
      <h4 ref={heading} tabIndex={-1} className="font-semibold outline-none">
        Backup from {longDate(toLocalDate(new Date(summary.exportedAt)))}
      </h4>
      <p className="mt-1">{describe(summary)}</p>
      {days && (
        <p className="mb-4 text-sm text-muted">
          {days.from === days.to ? `Entries from ${longDate(days.from)}` : `Entries from ${longDate(days.from)} to ${longDate(days.to)}`}
        </p>
      )}
      <Choices legend="How to restore it" options={MODES} value={mode} onChange={setMode} />
      <div className="mt-4 grid gap-2">
        <Button disabled={busy} onClick={() => void restore()}>
          {busy ? "Restoring…" : mode === "merge" ? "Merge into my diary" : "Replace my diary"}
        </Button>
        <Button variant="quiet" disabled={busy} onClick={onClose}>Cancel</Button>
      </div>
      <p role="alert" className="text-sm font-medium text-danger not-empty:mt-2">{problem}</p>
    </div>
  );
}
