import { useRouteError } from "react-router";
import { Button, ButtonLink } from "../ui/button";
import { Page, PageHeader } from "../ui/page";

export function NotFound() {
  return (
    <Page>
      <PageHeader title="Page not found" />
      <p className="mb-6 text-muted">This page doesn't exist, or the meal was deleted.</p>
      <ButtonLink to="/">Go to today</ButtonLink>
    </Page>
  );
}

export function CrashScreen() {
  const error = useRouteError();
  const name = error instanceof Error ? error.name : "";
  const storageBlocked = /OpenFailed|MissingAPI|InvalidState|Security/.test(name);
  return (
    <Page>
      <PageHeader title={storageBlocked ? "Your diary can't be opened" : "Something went wrong"} />
      <p className="mb-6 text-muted">
        {storageBlocked
          ? "This browser is blocking storage. Leave private browsing, or allow site data, then try again."
          : "Nothing you already saved has been removed. Reload to carry on."}
      </p>
      <Button onClick={() => window.location.assign(import.meta.env.BASE_URL)}>Reload</Button>
    </Page>
  );
}
