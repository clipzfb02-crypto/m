import { useState } from "react";
import { deleteEverything } from "../../data/backup";
import { Button } from "../../ui/button";
import { Field } from "../../ui/fields";

const WORD = "DELETE";

export function DeleteEverything({ busy, onSaveBackup }: { busy: boolean; onSaveBackup: () => void }) {
  const [open, setOpen] = useState(false);
  const [typed, setTyped] = useState("");
  const [error, setError] = useState<string>();
  const [deleting, setDeleting] = useState(false);

  const confirm = async () => {
    if (typed.trim() !== WORD) return setError(`Type ${WORD} in capital letters`);
    setDeleting(true);
    try {
      await deleteEverything();
    } catch {
      setDeleting(false);
      return setError("Your data couldn't be deleted. Close other tabs with this app and try again.");
    }
    // Starts fresh. With no connection the page can't load again, so stay on it: setup opens by itself.
    if (navigator.onLine) window.location.assign(import.meta.env.BASE_URL);
  };

  if (!open) {
    return (
      <Button variant="danger" className="w-full border border-danger" onClick={() => setOpen(true)}>
        Delete everything…
      </Button>
    );
  }
  return (
    <form
      className="grid gap-4 rounded-2xl border border-danger bg-surface p-4"
      onSubmit={(event) => {
        event.preventDefault();
        void confirm();
      }}
    >
      <p>
        This deletes every meal, photo, weight, target and setting in this browser. It can't be undone.
      </p>
      <Button variant="secondary" disabled={busy || deleting} onClick={onSaveBackup}>
        {busy ? "Preparing the file…" : "Save a backup first"}
      </Button>
      <Field
        label={`Type ${WORD} to confirm`}
        value={typed}
        onChange={(value) => {
          setTyped(value);
          setError(undefined);
        }}
        error={error}
        autoCapitalize="characters"
        autoCorrect="off"
        spellCheck={false}
        autoFocus
      />
      <div className="grid gap-2">
        <Button type="submit" variant="danger" className="border border-danger" disabled={deleting}>
          {deleting ? "Deleting…" : "Delete everything"}
        </Button>
        <Button
          variant="quiet"
          disabled={deleting}
          onClick={() => {
            setOpen(false);
            setTyped("");
            setError(undefined);
          }}
        >
          Cancel
        </Button>
      </div>
    </form>
  );
}
