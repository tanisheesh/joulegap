import { describe, expect, it } from "vitest";
import { ENERGY_RANGE, POWER_RANGE, isOnMap, logAxis, markPath } from "@/lib/chart";
import { COMPARISONS, MAIN_COMPARISONS, VERDICTS, type Verdict } from "@/lib/results";

describe("logAxis", () => {
  const axis = logAxis([0.1, 10], 0, 100);

  it("gives equal ratios equal distances", () => {
    expect([0.1, 1, 10].map(axis)).toEqual([0, 50, 100]);
  });

  it("stops at its ends", () => {
    expect([axis(0.001), axis(500)]).toEqual([0, 100]);
  });
});

describe("the ranges of the charts", () => {
  it("hide no power ratio at an edge, because only the speedup axis has a note", () => {
    for (const { power } of COMPARISONS) {
      expect(power).toBeGreaterThan(POWER_RANGE[0]);
      expect(power).toBeLessThan(POWER_RANGE[1]);
    }
  });

  it("hide no high energy ratio", () => {
    for (const { energy } of MAIN_COMPARISONS) expect(energy).toBeLessThan(ENERGY_RANGE[1]);
  });
});

describe("isOnMap", () => {
  it("accepts changes inside both axes", () => {
    expect(isOnMap(1.5, 1.2)).toBe(true);
  });

  it("refuses a change outside of either axis", () => {
    expect([isOnMap(50, 1.2), isOnMap(1.5, 9), isOnMap(0.01, 0.01)]).toEqual([false, false, false]);
  });
});

describe("markPath", () => {
  it("has its own shape for each kind of result", () => {
    const verdicts = Object.keys(VERDICTS) as Verdict[];
    const shapes = verdicts.map((verdict) => markPath(verdict, 10, 10, 5));
    expect(new Set(shapes).size).toBe(5);
  });
});
