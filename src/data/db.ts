import Dexie, { type EntityTable } from "dexie";
import type { Meal, Targets, WeightEntry } from "../domain/types";

export interface SettingRow {
  key: string;
  value: unknown;
}

export class DiaryDb extends Dexie {
  meals!: EntityTable<Meal, "id">;
  targets!: EntityTable<Targets, "effectiveFrom">;
  weights!: EntityTable<WeightEntry, "id">;
  settings!: EntityTable<SettingRow, "key">;

  constructor(name = "calorie-diary") {
    super(name);
    // Never edit a released version. Add version(2) with an upgrade and a test.
    this.version(1).stores({
      meals: "id, localDate",
      targets: "effectiveFrom",
      weights: "id, &localDate",
      settings: "key",
    });
  }
}

export const db = new DiaryDb();
