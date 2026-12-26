import { useLiveQuery } from "dexie-react-hooks";
import { Navigate, Outlet, ScrollRestoration, useLocation } from "react-router";
import { targets } from "../data/repositories";
import { Loading } from "../ui/page";
import { ToastProvider } from "../ui/toast";

export function Layout() {
  const { pathname } = useLocation();
  const inWelcome = pathname.startsWith("/welcome/");
  // Read again on leaving setup. The previous answer ("no targets yet") would send the user back to it.
  const loaded = useLiveQuery(async () => ({ inWelcome, targets: await targets.all() }), [inWelcome]);
  if (loaded?.inWelcome !== inWelcome) return <Loading />;
  const all = loaded.targets;

  if (all.length === 0 && !inWelcome) return <Navigate to="/welcome/goal" replace />;
  return (
    <ToastProvider>
      <Outlet context={{ targets: all }} />
      <ScrollRestoration />
    </ToastProvider>
  );
}
