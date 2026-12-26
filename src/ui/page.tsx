import { useEffect, useRef, type ReactNode } from "react";
import { Link } from "react-router";
import { APP_NAME } from "../app/config";
import { Icon } from "./icons";

export function Page({ children, wide = false }: { children: ReactNode; wide?: boolean }) {
  return (
    <main
      className={`mx-auto w-full px-4 pt-[max(1rem,env(safe-area-inset-top))] pb-[calc(2rem+env(safe-area-inset-bottom))] ${wide ? "max-w-md lg:max-w-4xl" : "max-w-md"}`}
    >
      {children}
    </main>
  );
}

/** Page title. Takes focus when the page opens so screen readers announce the change. */
export function PageHeader({ title, back }: { title: string; back?: { to: string; label: string } }) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    document.title = `${title} · ${APP_NAME}`;
    heading.current?.focus({ preventScroll: true });
  }, [title]);
  return (
    <header className="mb-6">
      {back && (
        <Link to={back.to} className="-ml-2 mb-2 inline-flex min-h-11 items-center gap-1 rounded-lg px-2 font-medium text-accent hover:bg-accent-soft">
          <Icon name="left" className="size-5" />
          {back.label}
        </Link>
      )}
      <h1 ref={heading} tabIndex={-1} className="text-3xl font-bold tracking-tight">
        {title}
      </h1>
    </header>
  );
}

export function Loading() {
  return (
    <p role="status" className="grid min-h-dvh place-items-center text-muted">
      Opening your diary…
    </p>
  );
}

export function Notice({ children }: { children: ReactNode }) {
  return <div className="rounded-xl border border-line bg-sunken px-4 py-3 text-sm">{children}</div>;
}
