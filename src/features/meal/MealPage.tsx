import { useLiveQuery } from "dexie-react-hooks";
import { useState } from "react";
import { useParams } from "react-router";
import { NotFound } from "../../app/problems";
import { meals } from "../../data/repositories";
import type { Meal } from "../../domain/types";
import { MealEditor } from "./MealEditor";

export function MealPage() {
  const { id = "" } = useParams();
  const meal = useLiveQuery(() => meals.get(id), [id]);
  // The editor keeps its own copy, so it isn't reset or unmounted by its own save or delete.
  const [opened, setOpened] = useState<Meal>();
  if (meal && opened?.id !== id) setOpened(meal);

  if (opened?.id === id) return <MealEditor key={id} meal={opened} />;
  return meal === null ? <NotFound /> : null;
}
