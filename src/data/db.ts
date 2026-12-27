import Dexie, { type EntityTable } from "dexie";
import type { Meal, SavedMeal, Targets, WaterEntry, WeightEntry } from "../domain/types";

export interface SettingRow {
  key: string;
  value: unknown;
}

export interface PhotoRow {
  id: string;
  blob: Blob;
}

export class DiaryDb extends Dexie {
  meals!: EntityTable<Meal, "id">;
  targets!: EntityTable<Targets, "effectiveFrom">;
  weights!: EntityTable<WeightEntry, "id">;
  settings!: EntityTable<SettingRow, "key">;
  photos!: EntityTable<PhotoRow, "id">;
  water!: EntityTable<WaterEntry, "id">;
  savedMeals!: EntityTable<SavedMeal, "id">;

  constructor(name = "calorie-diary") {
    super(name);
    // Never edit a released version. Add a new one, with a test that upgrades old data.
    this.version(1).stores({
      meals: "id, localDate",
      targets: "effectiveFrom",
      weights: "id, &localDate",
      settings: "key",
    });
    this.version(2).stores({ photos: "id", water: "id, localDate", savedMeals: "id" });
  }
}

export const db = new DiaryDb();
