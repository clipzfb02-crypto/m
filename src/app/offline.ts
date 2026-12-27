import { liveQuery } from "dexie";
import { useSyncExternalStore } from "react";
import { meals } from "../data/repositories";

const HOUR_MS = 3_600_000;
const WEEK_MS = 168 * HOUR_MS;

/** A downloaded new version that is waiting for the user to accept it. */
let waiting: ServiceWorker | null = null;
const listeners = new Set<() => void>();

function setWaiting(worker: ServiceWorker | null) {
  waiting = worker;
  for (const listener of listeners) listener();
}

/** Makes the app open without a connection, and protects the diary from being cleared to save space. */
export function startOffline(): void {
  void keepStorageAfterFirstMeal();
  // Missing on plain http, such as a phone on home Wi-Fi.
  if (import.meta.env.PROD && "serviceWorker" in navigator) {
    // Without it the app still works online, so a failure needs no message.
    register().catch(() => undefined);
  }
}

async function register() {
  const registration = await navigator.serviceWorker.register(`${import.meta.env.BASE_URL}sw.js`);
  // With no active version yet, this is the first install and there is nothing to update.
  if (registration.waiting && registration.active) setWaiting(registration.waiting);
  registration.addEventListener("updatefound", () => {
    const next = registration.installing;
    next?.addEventListener("statechange", () => {
      if (next.state === "installed" && registration.active) setWaiting(next);
    });
  });

  // An installed app can stay open for days without loading a page, which is when browsers check.
  let checkedAt = Date.now();
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState !== "visible" || Date.now() - checkedAt < HOUR_MS) return;
    checkedAt = Date.now();
    registration.update().catch(() => undefined);
  });
}

function acceptUpdate() {
  const reload = () => window.location.reload();
  // Another tab may have accepted it already.
  if (waiting?.state !== "installed") return reload();
  navigator.serviceWorker.addEventListener("controllerchange", reload, { once: true });
  waiting.postMessage("activate");
}

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => void listeners.delete(listener);
}

/**
 * A function that switches to the new version, or null when there is none. It reloads
 * this tab only, so offer it where nothing can be half typed, and never call it unasked.
 */
export const useAppUpdate = () => useSyncExternalStore(subscribe, () => (waiting ? acceptUpdate : null));

async function keepStorageAfterFirstMeal() {
  if (!navigator.storage?.persist || (await navigator.storage.persisted())) return;
  const subscription = liveQuery(() => meals.loggedDays("0000-01-01", "9999-12-31")).subscribe({
    next: (days) => {
      if (days.length === 0) return;
      subscription.unsubscribe();
      askToKeepStorage();
    },
    error: () => undefined,
  });
}

/** Some browsers show a question, so ask at most once a week. */
function askToKeepStorage() {
  const key = "askedToKeepStorage";
  if (Date.now() - Number(localStorage.getItem(key)) < WEEK_MS) return;
  localStorage.setItem(key, String(Date.now()));
  void navigator.storage.persist().catch(() => undefined);
}
