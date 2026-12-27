import { newId } from "../domain/id";
import { waterSchema, weightSchema, type WaterEntry, type WeightEntry } from "../domain/types";
import { db } from "./db";

export const weightLog = {
  /** Every weight, oldest first. */
  all: (): Promise<WeightEntry[]> => db.weights.orderBy("localDate").toArray(),
  /**
   * Saves the weight for a day, replacing any other weight on that day.
   * Pass the id to edit an entry, which can also move it to another day.
   */
  save: (value: Omit<WeightEntry, "id"> & { id?: string }): Promise<WeightEntry> =>
    db.transaction("rw", db.weights, async () => {
      const sameDay = await db.weights.where("localDate").equals(value.localDate).first();
      const entry = weightSchema.parse({ ...value, id: value.id ?? sameDay?.id ?? newId() });
      if (sameDay && sameDay.id !== entry.id) await db.weights.delete(sameDay.id);
      await db.weights.put(entry);
      return entry;
    }),
  remove: (id: string): Promise<void> => db.weights.delete(id),
};

const STAMP_LENGTH = 15;
const stampOf = ({ id }: WaterEntry) => Number(id.slice(0, STAMP_LENGTH)) || 0;

/** Makes the next entry for a day. Ids sort in the order they were added, which is what undo relies on. */
export function nextWater(sameDay: WaterEntry[], localDate: string, ml: number): WaterEntry {
  const stamp = Math.max(Date.now(), ...sameDay.map((entry) => stampOf(entry) + 1));
  return waterSchema.parse({ id: `${String(stamp).padStart(STAMP_LENGTH, "0")}-${newId()}`, localDate, ml });
}

export const totalWater = (entries: WaterEntry[]) => entries.reduce((sum, { ml }) => sum + ml, 0);

export const water = {
  /** One day's entries in the order they were added. */
  onDate: (localDate: string): Promise<WaterEntry[]> =>
    db.water.where("localDate").equals(localDate).sortBy("id"),
  total: async (localDate: string): Promise<number> => totalWater(await water.onDate(localDate)),
  save: async (entry: WaterEntry): Promise<void> => {
    await db.water.put(waterSchema.parse(entry));
  },
  add: (localDate: string, ml: number): Promise<WaterEntry> =>
    db.transaction("rw", db.water, async () => {
      const entry = nextWater(await water.onDate(localDate), localDate, ml);
      await water.save(entry);
      return entry;
    }),
  remove: (id: string): Promise<void> => db.water.delete(id),
  /** Removes the last entry added to a day and returns it, if there was one. */
  undoLast: (localDate: string): Promise<WaterEntry | undefined> =>
    db.transaction("rw", db.water, async () => {
      const last = (await water.onDate(localDate)).at(-1);
      if (last) await water.remove(last.id);
      return last;
    }),
};
