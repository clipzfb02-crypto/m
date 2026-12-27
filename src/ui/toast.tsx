import { createContext, use, useCallback, useEffect, useState, type ReactNode } from "react";

interface Toast {
  id: number;
  message: string;
  action?: { label: string; run: () => void };
}
type ShowToast = (toast: Omit<Toast, "id">) => void;

const ToastContext = createContext<ShowToast>(() => undefined);
export const useToast = () => use(ToastContext);

const VISIBLE_MS = 3_000;
const VISIBLE_WITH_ACTION_MS = 10_000;
let nextId = 0;

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toast, setToast] = useState<Toast | null>(null);
  const [held, setHeld] = useState(false);
  const show = useCallback<ShowToast>((next) => {
    nextId += 1;
    setHeld(false);
    setToast({ ...next, id: nextId });
  }, []);

  // The timer waits while the message is hovered or focused, so Undo can be reached.
  useEffect(() => {
    if (!toast || held) return;
    const timer = setTimeout(() => setToast(null), toast.action ? VISIBLE_WITH_ACTION_MS : VISIBLE_MS);
    return () => clearTimeout(timer);
  }, [toast, held]);

  return (
    <ToastContext value={show}>
      {children}
      <div role="status" className="pointer-events-none fixed inset-x-0 bottom-[calc(6rem+env(safe-area-inset-bottom))] z-20 flex justify-center px-4">
        {toast && (
          <div
            key={toast.id}
            onPointerEnter={() => setHeld(true)}
            onPointerLeave={() => setHeld(false)}
            onFocus={() => setHeld(true)}
            onBlur={() => setHeld(false)}
            className={`pointer-events-auto flex min-h-12 items-center gap-2 rounded-xl bg-ink py-1 pl-4 text-bg shadow-lg ${toast.action ? "pr-2" : "pr-4"}`}
          >
            <span className="py-2">{toast.message}</span>
            {toast.action && (
              <button
                type="button"
                className="min-h-11 rounded-lg px-3 font-bold underline underline-offset-4 focus-visible:outline-bg"
                onClick={() => {
                  toast.action?.run();
                  setToast(null);
                }}
              >
                {toast.action.label}
              </button>
            )}
          </div>
        )}
      </div>
    </ToastContext>
  );
}
