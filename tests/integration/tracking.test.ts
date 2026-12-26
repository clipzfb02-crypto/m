import "fake-indexeddb/auto";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { db } from "../../src/data/db";
import { nextWater, water, weightLog } from "../../src/data/tracking";

const day = "2026-12-26";

beforeEach(async () => {
  await db.delete();
  await db.open();
});
afterEach(() => {
  vi.restoreAllMocks();
});

describe("weights", () => {
  it("keep one per day, replacing on the same day", async () => {
    const first = await weightLog.save({ localDate: day, kg: 80 });
    const second = await weightLog.save({ localDate: day, kg: 79.5 });
    expect(second.id).toBe(first.id);
    expect(await weightLog.all()).toEqual([{ id: first.id, localDate: day, kg: 79.5 }]);
  });

  it("stay at one per day when saved twice at once", async () => {
    await Promise.all([weightLog.save({ localDate: day, kg: 80 }), weightLog.save({ localDate: day, kg: 80 })]);
    expect(await db.weights.count()).toBe(1);
  });

  it("are listed oldest first", async () => {
    for (const localDate of [day, "2026-11-01", "2026-03-08"]) await weightLog.save({ localDate, kg: 80 });
    expect((await weightLog.all()).map(({ localDate }) => localDate)).toEqual(["2026-03-08", "2026-11-01", day]);
  });

  it("can be edited, moved to another day, deleted and put back", async () => {
    const { id } = await weightLog.save({ localDate: day, kg: 80 });
    await weightLog.save({ localDate: "2026-12-24", kg: 82 });
    await weightLog.save({ id, localDate: "2026-12-24", kg: 81 });
    expect(await weightLog.all()).toEqual([{ id, localDate: "2026-12-24", kg: 81 }]);
    await weightLog.remove(id);
    expect(await weightLog.all()).toEqual([]);
    await weightLog.save({ id, localDate: "2026-12-24", kg: 81 });
    expect(await weightLog.all()).toHaveLength(1);
  });

  it("refuse impossible values and keep what was there", async () => {
    await weightLog.save({ localDate: day, kg: 80 });
    await expect(weightLog.save({ localDate: day, kg: 5 })).rejects.toThrow();
    await expect(weightLog.save({ localDate: "2026-02-30", kg: 80 })).rejects.toThrow();
    expect(await weightLog.all()).toMatchObject([{ kg: 80 }]);
  });
});

describe("water", () => {
  it("adds up one day at a time", async () => {
    await water.add(day, 250);
    await water.add(day, 500);
    await water.add("2026-12-25", 1000);
    expect(await water.total(day)).toBe(750);
    expect(await water.total("2026-12-24")).toBe(0);
  });

  it("undoes the last one, even when the clock stands still or goes back", async () => {
    const now = vi.spyOn(Date, "now").mockReturnValue(2_000);
    await water.add(day, 250);
    await water.add(day, 500);
    now.mockReturnValue(1_000);
    await water.add(day, 100);
    expect((await water.undoLast(day))?.ml).toBe(100);
    expect((await water.undoLast(day))?.ml).toBe(500);
    expect(await water.total(day)).toBe(250);
  });

  it("orders a new entry after every one it is given", () => {
    vi.spyOn(Date, "now").mockReturnValue(2_000);
    const first = nextWater([], day, 250);
    const second = nextWater([first], day, 250);
    const third = nextWater([second, first], day, 500);
    expect([third, first, second].sort((a, b) => a.id.localeCompare(b.id))).toEqual([first, second, third]);
  });

  it("has nothing to undo on an empty day", async () => {
    await water.add("2026-12-25", 250);
    expect(await water.undoLast(day)).toBeUndefined();
    expect(await water.total("2026-12-25")).toBe(250);
  });

  it("refuses impossible amounts", async () => {
    await expect(water.add(day, 0)).rejects.toThrow();
    await expect(water.save({ ...nextWater([], day, 250), ml: 9000 })).rejects.toThrow();
    expect(await db.water.count()).toBe(0);
  });
});
