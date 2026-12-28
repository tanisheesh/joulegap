import data from "@/data/results.json";

export type Verdict = "agrees" | "diverges" | "equivalent" | "no speedup" | "inconclusive";
export type BoostState = "default" | "reduced";
export type Pattern =
  "parallelism" | "smt" | "vectorisation" | "access order" | "allocation" | "waiting";
export type Size = "small" | "medium" | "large";

/** One comparison. Ratios are new version over old. */
export interface Comparison {
  state: BoostState;
  pattern: Pattern;
  workload: string;
  language: string;
  change: string;
  size: Size;
  speedup: number;
  power: number;
  energy: number;
  energyLow: number;
  energyHigh: number;
  verdict: Verdict;
}

export const PATTERNS: Record<Pattern, { title: string; text: string }> = {
  parallelism: { title: "More workers", text: "One worker becomes 2, 4, 6 or 12" },
  smt: { title: "Sharing cores", text: "6 workers become 12 on the same 6 cores" },
  vectorisation: { title: "Vector code", text: "A plain loop becomes SIMD or NumPy" },
  "access order": { title: "Memory order", text: "Data is read in the order it is stored" },
  allocation: { title: "Buffer reuse", text: "One buffer replaces a new one each time" },
  waiting: { title: "Spinning", text: "A sleeping wait becomes a busy loop" },
};
export const PATTERN_KEYS = Object.keys(PATTERNS) as Pattern[];

export const VERDICTS: Record<Verdict, string> = {
  agrees: "Time and energy agree",
  diverges: "Faster, but more energy",
  equivalent: "Same energy within 5%",
  "no speedup": "No speedup",
  inconclusive: "Undecided",
};

// TypeScript reads the words in a JSON file as plain strings. A unit test checks the values.
export const COMPARISONS = data.rows as readonly Comparison[];
export const FACTS = data.facts;
export const EXAMPLE_OUTPUT: readonly string[] = data.example;

export const MAIN_COMPARISONS = COMPARISONS.filter((row) => row.state === "default");

/** A ratio without an exponent: 0.00492×, 1.07×, 201×. */
export function formatRatio(value: number): string {
  if (value >= 100) return `${value.toFixed(0)}×`;
  if (value >= 1) return `${value.toFixed(2)}×`;
  return `${Number(value.toPrecision(3))}×`;
}

/** What a speedup and a power ratio mean for energy, in one sentence. */
export function describeChange(speedup: number, power: number): string {
  const change = Math.round((power / speedup - 1) * 100);
  const pace = speedup > 1 ? "Faster" : speedup < 1 ? "Slower" : "Same speed";
  if (change === 0) return `${pace}, and about the same energy.`;
  const amount = `${Math.abs(change)}% ${change > 0 ? "more" : "less"} energy`;
  const surprising = (speedup > 1 && change > 0) || (speedup < 1 && change < 0);
  return `${pace}, ${surprising ? "but" : "and"} ${amount}.`;
}

/** The number in an input, or null if it is not between 0.01 and 1000. */
export function parseRatio(text: string): number | null {
  const value = text.trim() === "" ? Number.NaN : Number(text);
  return value >= 0.01 && value <= 1000 ? value : null;
}
