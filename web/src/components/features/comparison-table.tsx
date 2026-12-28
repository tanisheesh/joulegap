import { VERDICTS, formatRatio, type Comparison } from "@/lib/results";

const HEADS = ["Workload", "Change", "Speedup", "Power", "Energy", "Result"];
const CELL = "py-2.5 pr-5 whitespace-nowrap";

export function ComparisonTable({ rows }: { rows: readonly Comparison[] }) {
  return (
    <table className="w-full border-collapse text-left text-sm tabular-nums">
      <caption className="sr-only">
        Speedup is old time over new time. Power and energy are new version over old.
      </caption>
      <thead>
        <tr className="border-b border-line text-[13px] text-quiet">
          {HEADS.map((head) => (
            <th key={head} scope="col" className={`${CELL} font-medium`}>
              {head}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr
            key={`${row.workload}-${row.language}-${row.pattern}-${row.change}-${row.size}`}
            className="border-b border-line"
          >
            <th scope="row" className={`${CELL} font-semibold`}>
              {row.workload}{" "}
              <span className="text-[13px] font-normal text-quiet">
                {row.language}, {row.size}
              </span>
            </th>
            <td className={CELL}>{row.change}</td>
            <td className={CELL}>{formatRatio(row.speedup)}</td>
            <td className={CELL}>{formatRatio(row.power)}</td>
            <td className={CELL}>{formatRatio(row.energy)}</td>
            <td className={CELL}>{VERDICTS[row.verdict]}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
