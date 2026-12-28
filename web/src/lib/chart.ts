import type { Verdict } from "@/lib/results";

export const SPEEDUP_RANGE = [0.16, 11] as const;
export const POWER_RANGE = [0.85, 3.2] as const;
export const ENERGY_RANGE = [0.1, 6.5] as const;

const round = (value: number) => Math.round(value * 10) / 10;

/** Maps a ratio to a coordinate on a log scale. Values outside the range sit on the edge. */
export function logAxis([low, high]: readonly [number, number], start: number, end: number) {
  return (value: number) => {
    const inside = Math.min(Math.max(value, low), high);
    return round(start + (Math.log(inside / low) / Math.log(high / low)) * (end - start));
  };
}

/** Whether a change can be drawn at its true place in the main chart. */
export function isOnMap(speedup: number, power: number): boolean {
  return (
    speedup >= SPEEDUP_RANGE[0] &&
    speedup <= SPEEDUP_RANGE[1] &&
    power >= POWER_RANGE[0] &&
    power <= POWER_RANGE[1]
  );
}

/** Every verdict has its own shape, so that colour is never the only sign. */
export function markPath(verdict: Verdict, x: number, y: number, size: number): string {
  if (verdict === "agrees") {
    return `M${x - size} ${y}a${size} ${size} 0 1 0 ${2 * size} 0a${size} ${size} 0 1 0 ${-2 * size} 0Z`;
  }
  if (verdict === "diverges") {
    const s = round(size * 1.35);
    return `M${x} ${round(y - s)}L${round(x + s)} ${round(y + s * 0.8)}H${round(x - s)}Z`;
  }
  if (verdict === "equivalent") {
    return `M${round(x - size)} ${round(y - size)}h${2 * size}v${2 * size}h${-2 * size}Z`;
  }
  if (verdict === "no speedup") {
    const s = round(size * 1.4);
    return `M${round(x - s)} ${round(y - s * 0.4)}h${2 * s}v${round(s * 0.8)}h${-2 * s}Z`;
  }
  const s = round(size * 1.3);
  return `M${x} ${round(y - s)}L${round(x + s)} ${y}L${x} ${round(y + s)}L${round(x - s)} ${y}Z`;
}

export const MARK_FILL: Record<Verdict, string> = {
  agrees: "fill-blue",
  diverges: "fill-orange",
  equivalent: "fill-gray",
  "no speedup": "fill-gray",
  inconclusive: "fill-gray",
};
