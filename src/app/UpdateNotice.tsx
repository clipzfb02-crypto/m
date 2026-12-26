import { Button } from "../ui/button";
import { Notice } from "../ui/page";
import { useAppUpdate } from "./offline";

/** Updating reloads the page, so only show this on screens without a form. */
export function UpdateNotice() {
  const update = useAppUpdate();
  if (!update) return null;
  return (
    <Notice>
      <div role="status" className="flex items-center gap-2">
        <p className="flex-1">A new version is ready.</p>
        <Button variant="quiet" className="-mr-2 px-3!" onClick={update}>Update</Button>
      </div>
    </Notice>
  );
}
