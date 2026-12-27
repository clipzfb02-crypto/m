import { useSyncExternalStore } from "react";
import { toLocalDate } from "../domain/dates";

function subscribe(onChange: () => void) {
  const timer = setInterval(onChange, 30_000);
  document.addEventListener("visibilitychange", onChange);
  return () => {
    clearInterval(timer);
    document.removeEventListener("visibilitychange", onChange);
  };
}

/** Today's local date. Updates if the app is left open past midnight. */
export const useToday = () => useSyncExternalStore(subscribe, () => toLocalDate(new Date()));
