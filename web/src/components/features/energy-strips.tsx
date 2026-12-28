import { ENERGY_RANGE, MARK_FILL, logAxis, markPath } from "@/lib/chart";
import { MAIN_COMPARISONS, PATTERNS, PATTERN_KEYS, formatRatio, type Pattern } from "@/lib/results";

const x = logAxis(ENERGY_RANGE, 10, 390);
const GRID =
  "grid grid-cols-2 gap-x-6 gap-y-2 md:grid-cols-[17rem_minmax(0,1fr)_8.5rem_9rem] md:items-center";
const NAME = "block text-[13px] text-quiet md:sr-only";

function Strip({ pattern }: { pattern: Pattern }) {
  const rows = MAIN_COMPARISONS.filter((row) => row.pattern === pattern);
  const energies = rows.map((row) => row.energy);
  const powers = rows.map((row) => row.power);
  const diverging = rows.filter((row) => row.verdict === "diverges");
  const agreeing = rows.filter((row) => row.verdict === "agrees");
  const { title, text } = PATTERNS[pattern];
  const others = rows.filter((row) => row.verdict !== "diverges");
  return (
    <li
      className={`${GRID} border-b border-line py-3.5 ${diverging.length > 0 ? "-mx-3 bg-wedge px-3" : ""}`}
    >
      <div className="max-md:col-span-2">
        <h3 className="font-semibold">{title}</h3>
        <p className={`text-[13px] ${diverging.length > 0 ? "text-ink" : "text-quiet"}`}>{text}</p>
      </div>
      <svg
        viewBox="0 0 400 32"
        role="img"
        aria-label={`${title}: energy ratios from ${formatRatio(Math.min(...energies))} to ${formatRatio(Math.max(...energies))}`}
        className="h-auto w-full max-md:col-span-2"
      >
        <path className="stroke-line" d="M10 16H390" />
        <path className="stroke-gray" d={`M${x(1)} 2V30`} />
        {[...others, ...diverging].map((row) => (
          <path
            key={`${row.workload}-${row.language}-${row.change}-${row.size}`}
            d={markPath(row.verdict, x(row.energy), 16, 4.5)}
            strokeWidth={1.25}
            className={`${MARK_FILL[row.verdict]} stroke-page`}
          />
        ))}
      </svg>
      <p className="text-[15px] tabular-nums">
        <span className={`${NAME} ${diverging.length > 0 ? "text-ink" : ""}`}>Power </span>
        {Math.min(...powers).toFixed(2)} to {formatRatio(Math.max(...powers))}
      </p>
      <p className="text-[15px] tabular-nums">
        <span className={`${NAME} ${diverging.length > 0 ? "text-ink" : ""}`}>
          Time and energy{" "}
        </span>
        {diverging.length > 0
          ? `${diverging.length} of ${rows.length} diverge`
          : `${agreeing.length} of ${rows.length} agree`}
      </p>
    </li>
  );
}

/** The energy ratios of each kind of change on a shared axis, with a line where nothing changes. */
export function EnergyStrips() {
  return (
    <>
      <div
        aria-hidden="true"
        className={`${GRID} border-b border-line pb-2 text-[13px] text-quiet md:items-end`}
      >
        <span className="max-md:hidden">Change</span>
        <div className="max-md:col-span-2">
          Energy, new ÷ old
          <svg viewBox="0 0 400 18" className="mt-1 h-auto w-full">
            {[0.1, 0.2, 0.5, 1, 2, 5].map((value) => (
              <text
                key={value}
                x={x(value)}
                y={13}
                textAnchor={value === ENERGY_RANGE[0] ? "start" : "middle"}
                className="fill-quiet font-mono text-[11px] md:text-[8px]"
              >
                {value}×
              </text>
            ))}
          </svg>
        </div>
        <span className="max-md:hidden">Power</span>
        <span className="max-md:hidden">Time and energy</span>
      </div>
      <ul>
        {PATTERN_KEYS.map((pattern) => (
          <Strip key={pattern} pattern={pattern} />
        ))}
      </ul>
      <p className="mt-4 text-sm leading-6 text-quiet">
        Energy ratios on a log scale. Left of the line saves energy. Marks at the left edge are at
        0.1× or below.
      </p>
    </>
  );
}
