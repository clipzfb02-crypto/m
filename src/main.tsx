import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter } from "react-router";
import { RouterProvider } from "react-router/dom";
import { Layout } from "./app/Layout";
import { CrashScreen, NotFound } from "./app/problems";
import "./app/styles.css";
import { startOffline } from "./app/offline";
import { applyTheme, getTheme } from "./app/theme";
import { AddPage } from "./features/add/AddPage";
import { HomePage } from "./features/dashboard/HomePage";
import { MealPage } from "./features/meal/MealPage";
import { OnboardingPage } from "./features/onboarding/OnboardingPage";
import { ProgressPage } from "./features/progress/ProgressPage";
import { SettingsPage } from "./features/settings/SettingsPage";
import { TargetsPage } from "./features/settings/TargetsPage";

applyTheme(getTheme());
startOffline();

const routes = [
  {
    element: <Layout />,
    errorElement: <CrashScreen />,
    children: [
      { index: true, element: <HomePage /> },
      { path: "meal/new", element: <AddPage /> },
      { path: "meal/:id", element: <MealPage /> },
      { path: "progress", element: <ProgressPage /> },
      { path: "settings", element: <SettingsPage /> },
      { path: "settings/targets", element: <TargetsPage /> },
      { path: "welcome/:step", element: <OnboardingPage /> },
      { path: "*", element: <NotFound /> },
    ],
  },
];
// "/" normally, or the folder the app lives in on GitHub Pages.
const router = createBrowserRouter(routes, { basename: import.meta.env.BASE_URL });

const root = document.getElementById("root");
if (!root) throw new Error("Missing #root");
createRoot(root).render(
  <StrictMode>
    <RouterProvider router={router} />
  </StrictMode>,
);
