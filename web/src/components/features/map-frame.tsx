import { POWER_RANGE, type logAxis } from "@/lib/chart";

interface MapFrameProps {
  width: number;
  height: number;
  x: ReturnType<typeof logAxis>;
  y: ReturnType<typeof logAxis>;
  left: number;
  right: number;
  top: number;
  bottom: number;
}

const TICK = "fill-quiet font-mono text-[11px]";

/** Grid, axes, the wedge of changes that are faster but use more energy, and the zone names. */
export function MapFrame({ width, height, x, y, left, right, top, bottom }: MapFrameProps) {
  const zone = `font-semibold ${width < 500 ? "text-[11px]" : "text-[13px]"}`;
  // On the diagonal, power goes up exactly as much as speed, so energy stays the same.
  const [floor, ceiling] = POWER_RANGE;
  const end = x(ceiling);
  return (
    <>
      <path className="fill-wedge" d={`M${x(1)} ${y(1)}L${end} ${top}H${x(1)}Z`} />
      {[1, 1.5, 2, 3].map((value) => (
        <g key={value}>
          <path className="stroke-line" d={`M${left} ${y(value)}H${right}`} />
          <text className={TICK} x={left - 8} y={y(value) + 4} textAnchor="end">
            {value}×
          </text>
        </g>
      ))}
      {[0.2, 0.5, 1, 2, 5, 10].map((value) => (
        <g key={value}>
          <path className="stroke-line" d={`M${x(value)} ${top}V${bottom}`} />
          <text className={TICK} x={x(value)} y={bottom + 18} textAnchor="middle">
            {value}×
          </text>
        </g>
      ))}
      <path className="stroke-ink" strokeWidth={1.75} d={`M${x(floor)} ${bottom}L${end} ${top}`} />
      <path className="stroke-gray" d={`M${x(1)} ${top}V${bottom}`} />
      <text className={`${zone} fill-ink`} x={end + 12} y={top + 12}>
        Same energy
      </text>
      <text className={`${zone} fill-ink`} x={x(1) - 10} y={top + 12} textAnchor="end">
        Slower
      </text>
      <text className={`${zone} fill-orange-ink`} x={x(1) + 8} y={top + 12}>
        Faster,
      </text>
      <text className={`${zone} fill-orange-ink`} x={x(1) + 8} y={top + 27}>
        more energy
      </text>
      <text className={`${zone} fill-accent`} x={right - 4} y={y(1.6)} textAnchor="end">
        Faster, less energy
      </text>
      <text
        className="fill-quiet text-[13px]"
        x={(left + right) / 2}
        y={height - 8}
        textAnchor="middle"
      >
        Speedup (old time ÷ new time)
      </text>
    </>
  );
}
