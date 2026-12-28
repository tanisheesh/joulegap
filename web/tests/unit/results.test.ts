import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { COMPARE_COMMAND } from "@/data/content";
import {
  COMPARISONS,
  EXAMPLE_OUTPUT,
  FACTS,
  MAIN_COMPARISONS,
  PATTERNS,
  VERDICTS,
  describeChange,
  formatRatio,
  parseRatio,
} from "@/lib/results";
import { DESCRIPTION } from "@/lib/site";

const read = (path: string) =>
  readFileSync(new URL(`../../../${path}`, import.meta.url), "utf8").replaceAll("\r\n", "\n");

describe("the exported results", () => {
  it("hold every saved comparison with its numbers", () => {
    const [head = "", ...lines] = read("results/main/comparisons.csv").trim().split("\n");
    const names = head.split(",");
    const pick = (line: string, name: string) => line.split(",")[names.indexOf(name)];
    const saved = lines.map((line) =>
      ["state", "pattern", "size", "verdict"]
        .map((name) => pick(line, name))
        .concat(["speedup", "power_ratio", "energy_ratio"].map((n) => `${Number(pick(line, n))}`))
        .join("|"),
    );
    const shown = COMPARISONS.map((row) =>
      [row.state, row.pattern, row.size, row.verdict, row.speedup, row.power, row.energy].join("|"),
    );
    expect(shown.sort()).toEqual(saved.sort());
  });

  it("use only known words", () => {
    for (const row of COMPARISONS) {
      expect(PATTERNS).toHaveProperty([row.pattern]);
      expect(VERDICTS).toHaveProperty([row.verdict]);
      expect(["default", "reduced"]).toContain(row.state);
      expect(["small", "medium", "large"]).toContain(row.size);
    }
  });

  it("add up to the numbers in the text", () => {
    expect(MAIN_COMPARISONS).toHaveLength(FACTS.total);
    expect(COMPARISONS).toHaveLength(FACTS.total + FACTS.reducedTotal);
    expect(MAIN_COMPARISONS.filter((row) => row.verdict === "agrees")).toHaveLength(FACTS.agree);
  });
});

describe("the text", () => {
  it("shows the output of the command above it", () => {
    expect(EXAMPLE_OUTPUT.join("\n")).toBe(read("results/examples/compare-primes.txt").trimEnd());
    expect(COMPARE_COMMAND).toContain("--workers 1 --");
  });

  it("has a description that search results do not cut", () => {
    expect(DESCRIPTION.length).toBeGreaterThanOrEqual(150);
    expect(DESCRIPTION.length).toBeLessThanOrEqual(160);
  });
});

describe("formatRatio", () => {
  it.each([
    [201.2, "201×"],
    [1.0725, "1.07×"],
    [0.39, "0.39×"],
    [0.004919, "0.00492×"],
  ])("writes %d as %s", (value, text) => {
    expect(formatRatio(value)).toBe(text);
  });
});

describe("describeChange", () => {
  it.each([
    [1.5, 1.2, "Faster, and 20% less energy."],
    [1.2, 1.5, "Faster, but 25% more energy."],
    [0.5, 1, "Slower, and 100% more energy."],
    [0.8, 0.4, "Slower, but 50% less energy."],
    [2, 2, "Faster, and about the same energy."],
    [1, 2, "Same speed, and 100% more energy."],
  ])("explains speedup %d at power %d", (speedup, power, text) => {
    expect(describeChange(speedup, power)).toBe(text);
  });
});

describe("parseRatio", () => {
  it.each(["", " ", "abc", "0", "-1", "1001", "Infinity"])("refuses %j", (text) => {
    expect(parseRatio(text)).toBeNull();
  });

  it("accepts the ends of the range", () => {
    expect([parseRatio("0.01"), parseRatio("1000")]).toEqual([0.01, 1000]);
  });
});
