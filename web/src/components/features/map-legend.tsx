import { MARK_FILL, markPath } from "@/lib/chart";
import type { Verdict } from "@/lib/results";

const ENTRIES: readonly { verdict: Verdict; label: string }[] = [
  { verdict: "agrees", label: "Time and energy agree" },
  { verdict: "diverges", label: "Faster, but more energy" },
  { verdict: "equivalent", label: "Same energy within 5%" },
  { verdict: "no speedup", label: "No speedup" },
  { verdict: "inconclusive", label: "Undecided" },
];

export function MapLegend() {
  return (
    <ul className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-[13px] text-quiet">
      {ENTRIES.map(({ verdict, label }) => (
        <li key={verdict} className="flex items-center gap-1.5">
          <svg viewBox="0 0 14 14" aria-hidden="true" className="size-3.5">
            <path d={markPath(verdict, 7, 7, 4.5)} className={MARK_FILL[verdict]} />
          </svg>
          {label}
        </li>
      ))}
    </ul>
  );
}
