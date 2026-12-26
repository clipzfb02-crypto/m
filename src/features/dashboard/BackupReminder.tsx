import { useLiveQuery } from "dexie-react-hooks";
import { useToday } from "../../app/useToday";
import { backupStatus } from "../../data/backup";
import { Button, ButtonLink } from "../../ui/button";
import { Notice } from "../../ui/page";

/** Shown after 30 days without a backup. Dismissing it starts another 30 days. */
export function BackupReminder() {
  const today = useToday();
  const status = useLiveQuery(
    async () => ({ due: await backupStatus.reminderDue(new Date()), last: await backupStatus.last() }),
    [today],
  );
  if (!status?.due) return null;
  return (
    <Notice>
      <p>
        {status.last ? "Your last backup is more than 30 days old." : "You haven't saved a backup yet."} Your diary is kept only in
        this browser, and clearing browser data deletes it.
      </p>
      <div className="mt-1 -ml-3 flex flex-wrap">
        <ButtonLink variant="quiet" className="px-3!" to="/settings#backup">Back up</ButtonLink>
        <Button variant="quiet" className="px-3!" onClick={() => void backupStatus.dismissReminder(new Date())}>Not now</Button>
      </div>
    </Notice>
  );
}
