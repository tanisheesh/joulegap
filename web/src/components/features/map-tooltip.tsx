import { VERDICTS, formatRatio, type Comparison } from "@/lib/results";

interface MapTooltipProps {
  row: Comparison;
  /** Position inside the chart, from 0 to 1. */
  left: number;
  top: number;
}

export function MapTooltip({ row, left, top }: MapTooltipProps) {
  const flipped = left > 0.5;
  return (
    <div
      className="pointer-events-none absolute z-10 grid w-max max-w-[48%] -translate-y-1/2 rounded-md border border-gray bg-page px-3 py-2 text-[13px] leading-snug sm:max-w-60"
      style={{
        top: `${top * 100}%`,
        ...(flipped
          ? { right: `calc(${(1 - left) * 100}% + 14px)` }
          : { left: `calc(${left * 100}% + 14px)` }),
      }}
    >
      <strong className="font-semibold">{row.workload}</strong>
      <span className="text-quiet">
        {row.language}, {row.size}
      </span>
      <span>{row.change}</span>
      <span>
        Speed {formatRatio(row.speedup)}, power {formatRatio(row.power)}
      </span>
      <span>Energy {formatRatio(row.energy)}</span>
      <span className="font-semibold">{VERDICTS[row.verdict]}</span>
    </div>
  );
}
