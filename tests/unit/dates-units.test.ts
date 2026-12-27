import { describe, expect, it } from "vitest";
import { addDays, ageOn, isLocalDate, relativeDay, slotForTime, toLocalDate, toLocalTime, toTimestamp, weekOf } from "../../src/domain/dates";
import { cmToFeetInches, feetInchesToCm, formatHeight, formatWeight, formatWhole, kgToLb, lbToKg, parseNumber, toInput } from "../../src/domain/units";

describe("dates (New York time)", () => {
  it("runs in a zone with daylight saving", () => {
    expect(new Date("2026-01-15T12:00:00Z").getTimezoneOffset()).toBe(300);
  });

  it("uses the local day either side of midnight", () => {
    expect(toLocalDate(new Date("2026-01-16T04:59:00Z"))).toBe("2026-01-15");
    expect(toLocalDate(new Date("2026-01-16T05:00:00Z"))).toBe("2026-01-16");
  });

  it("steps one day at a time across both clock changes and year end", () => {
    expect(addDays("2026-03-07", 1)).toBe("2026-03-08");
    expect(addDays("2026-03-08", 1)).toBe("2026-03-09");
    expect(addDays("2026-11-01", 1)).toBe("2026-11-02");
    expect(addDays("2026-01-01", -1)).toBe("2025-12-31");
    expect(addDays("2028-02-28", 1)).toBe("2028-02-29");
  });

  it("round-trips local times, and keeps the day for a time the clocks skip", () => {
    for (const day of ["2026-03-08", "2026-11-01", "2026-07-04"]) {
      const date = new Date(toTimestamp(day, "23:30"));
      expect([toLocalDate(date), toLocalTime(date)]).toEqual([day, "23:30"]);
    }
    expect(toLocalDate(new Date(toTimestamp("2026-03-08", "02:30")))).toBe("2026-03-08");
  });

  it("builds Monday-to-Sunday weeks", () => {
    expect(weekOf("2026-12-27")).toEqual(weekOf("2026-12-21"));
    expect(weekOf("2026-12-27")[0]).toBe("2026-12-21");
    expect(weekOf("2026-12-28")[0]).toBe("2026-12-28");
  });

  it("counts age from the birthday", () => {
    expect(ageOn("2000-06-15", "2026-06-14")).toBe(25);
    expect(ageOn("2000-06-15", "2026-06-15")).toBe(26);
    expect(ageOn("2008-02-29", "2026-02-28")).toBe(17);
  });

  it("rejects dates that don't exist", () => {
    expect(isLocalDate("2026-02-30")).toBe(false);
    expect(isLocalDate("2026-2-3")).toBe(false);
    expect(isLocalDate(null)).toBe(false);
    expect(isLocalDate("2026-02-28")).toBe(true);
  });

  it("labels days and guesses the meal", () => {
    expect(relativeDay("2026-12-26", "2026-12-26")).toBe("Today");
    expect(relativeDay("2026-12-25", "2026-12-26")).toBe("Yesterday");
    expect(relativeDay("2026-12-23", "2026-12-26")).toBe("Wed, Dec 23");
    expect(["08:00", "12:30", "16:00", "19:00", "23:00"].map(slotForTime)).toEqual(["breakfast", "lunch", "snack", "dinner", "snack"]);
  });
});

describe("units", () => {
  it("converts both ways", () => {
    expect(lbToKg(kgToLb(80))).toBeCloseTo(80);
    expect(feetInchesToCm(5, 11)).toBeCloseTo(180.34);
    expect(cmToFeetInches(180.34)).toEqual({ feet: 5, inches: 11 });
    expect(cmToFeetInches(182.8)).toEqual({ feet: 6, inches: 0 });
  });

  it("reads typed numbers, including a decimal comma", () => {
    expect(parseNumber(" 12,5 ")).toBe(12.5);
    expect(parseNumber(".5")).toBe(0.5);
    for (const bad of ["", "abc", "-3", "1e5", "1.2.3", "."]) expect(parseNumber(bad)).toBeUndefined();
  });

  it("rounds only for display", () => {
    expect(formatWhole(1897.84)).toBe("1,898");
    expect(formatWhole(-0.2)).toBe("0");
    expect(toInput(12.34)).toBe("12.3");
    expect(toInput(undefined)).toBe("");
    expect(formatWeight(80, "imperial")).toBe("176.4 lb");
    expect(formatHeight(180, "metric")).toBe("180 cm");
    expect(formatHeight(180.34, "imperial")).toBe("5 ft 11 in");
  });
});
