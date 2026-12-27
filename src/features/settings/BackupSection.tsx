import { useLiveQuery } from "dexie-react-hooks";
import { useEffect, useRef, useState } from "react";
import { useLocation } from "react-router";
import { useToday } from "../../app/useToday";
import { backupStatus } from "../../data/backup";
import { toLocalDate } from "../../domain/dates";
import { Button } from "../../ui/button";
import { DeleteEverything } from "./DeleteEverything";
import { backUpDate, useExports } from "./exports";
import { RestoreBackup } from "./RestoreBackup";

export function BackupSection() {
  const { hash } = useLocation();
  const section = useRef<HTMLElement>(null);
  const today = useToday();
  const last = useLiveQuery(() => backupStatus.last());
  const [includePhotos, setIncludePhotos] = useState(true);
  const { busy, saveBackup, saveCsv } = useExports();

  // The reminder links here. The page is still loading when the browser would normally scroll.
  useEffect(() => {
    if (hash === "#backup") section.current?.scrollIntoView();
  }, [hash]);

  return (
    <section ref={section} id="backup" className="mb-8 scroll-mt-4">
      <h2 className="mb-2 text-lg font-bold">Your data</h2>
      <p className="text-muted">
        Your diary is stored only in this browser. Clearing your browser data deletes it, so save a backup now and then.
      </p>

      <h3 className="mt-5 font-semibold">Back up</h3>
      {last !== undefined && (
        <p className="text-sm text-muted">Last backup: {last ? backUpDate(toLocalDate(new Date(last)), today) : "never"}</p>
      )}
      <label className="my-1 flex min-h-11 items-center gap-3">
        <input
          type="checkbox"
          checked={includePhotos}
          onChange={(event) => setIncludePhotos(event.target.checked)}
          className="size-5 shrink-0 accent-accent"
        />
        <span>
          Include photos <span className="text-sm text-muted">(larger file)</span>
        </span>
      </label>
      <div className="grid gap-2">
        <Button variant="secondary" disabled={busy !== null} onClick={() => void saveBackup(includePhotos)}>
          {busy === "backup" ? "Preparing the file…" : "Save a backup"}
        </Button>
        <Button variant="secondary" disabled={busy !== null} onClick={() => void saveCsv()}>
          {busy === "csv" ? "Preparing the file…" : "Export a spreadsheet (CSV)"}
        </Button>
      </div>
      <p className="mt-2 text-sm text-muted">
        Anyone who opens these files can read your diary. A CSV can't be restored, so save a backup as well.
      </p>

      <h3 className="mt-6 mb-2 font-semibold">Restore</h3>
      <RestoreBackup />

      <h3 className="mt-6 mb-2 font-semibold">Delete</h3>
      <DeleteEverything busy={busy !== null} onSaveBackup={() => void saveBackup(true)} />
    </section>
  );
}
