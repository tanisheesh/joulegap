import { MAIN_COMPARISONS, formatRatio, type Size } from "@/lib/results";

const WAITS: Record<Size, string> = { small: "0.1 ms", medium: "1 ms", large: "5 ms" };
const SIZES = Object.keys(WAITS) as Size[];
const CELL = "px-3 py-2.5";

const ROWS = SIZES.flatMap((size) =>
  MAIN_COMPARISONS.filter((row) => row.pattern === "waiting" && row.size === size).sort((a, b) =>
    b.language.localeCompare(a.language),
  ),
);

/** Sleep against spin for each wait length and language. */
export function WaitingTable() {
  return (
    <table className="w-full border-collapse text-left tabular-nums">
      <caption className="sr-only">Spinning compared with sleeping</caption>
      <thead>
        <tr className="border-b border-line text-[13px] text-quiet">
          <th scope="col" className={`${CELL} font-medium`}>
            Wait
          </th>
          <th scope="col" className={`${CELL} font-medium`}>
            Speedup
          </th>
          <th scope="col" className={`${CELL} font-medium`}>
            Energy, 95% interval
          </th>
        </tr>
      </thead>
      <tbody>
        {ROWS.map((row) => (
          <tr
            key={`${row.size}-${row.language}`}
            className={`border-b border-line ${row.verdict === "diverges" ? "bg-wedge" : ""}`}
          >
            <th scope="row" className={`${CELL} font-semibold`}>
              {WAITS[row.size]} <span className="text-[13px] font-normal">{row.language}</span>
            </th>
            <td className={CELL}>{formatRatio(row.speedup)}</td>
            <td className={CELL}>
              {formatRatio(row.energy)}{" "}
              <span className="text-[13px] max-sm:block">
                {formatRatio(row.energyLow)} to {formatRatio(row.energyHigh)}
              </span>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
