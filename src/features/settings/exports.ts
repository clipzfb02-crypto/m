import { useState } from "react";
import { backupStatus, createBackup } from "../../data/backup";
import { meals } from "../../data/repositories";
import { mealsToCsv } from "../../domain/csv";
import { formatDay, relativeDay, toLocalDate } from "../../domain/dates";
import { useToast } from "../../ui/toast";
import { SLOT_LABEL, SOURCE_LABEL } from "../meal/labels";

/** Includes the year, because backups can be old. */
export const longDate = (localDate: string) => formatDay(localDate, { year: "numeric", month: "long", day: "numeric" });

export function backUpDate(localDate: string, today: string): string {
  const relative = relativeDay(localDate, today);
  return relative === "Today" || relative === "Yesterday" ? relative.toLowerCase() : longDate(localDate);
}

function download(file: Blob, name: string) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(file);
  link.download = name;
  link.click();
  // Some phones start reading the file only after the user confirms.
  setTimeout(() => URL.revokeObjectURL(link.href), 60_000);
}

export function useExports() {
  const toast = useToast();
  const [busy, setBusy] = useState<"backup" | "csv" | null>(null);

  const run = async (kind: "backup" | "csv", task: () => Promise<void>) => {
    if (busy) return;
    setBusy(kind);
    try {
      await task();
    } catch {
      toast({ message: "The file couldn't be made. Your diary hasn't changed." });
    } finally {
      setBusy(null);
    }
  };

  return {
    busy,
    saveBackup: (includePhotos: boolean) =>
      run("backup", async () => {
        const { file, name, exportedAt, missingPhotos } = await createBackup({ includePhotos });
        download(file, name);
        await backupStatus.made(exportedAt);
        if (missingPhotos > 0) {
          toast({ message: `Backup made without ${missingPhotos} ${missingPhotos === 1 ? "photo" : "photos"} that couldn't be read` });
        }
      }),
    saveCsv: () =>
      run("csv", async () => {
        const csv = mealsToCsv(await meals.between("0000-01-01", "9999-12-31"), { slot: SLOT_LABEL, source: SOURCE_LABEL });
        // The mark at the start makes Excel read accented letters correctly.
        download(new Blob(["\uFEFF", csv], { type: "text/csv" }), `calorie-diary-${toLocalDate(new Date())}.csv`);
      }),
  };
}
