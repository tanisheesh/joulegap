"use client";

import { useState, type ReactNode } from "react";
import { ComparisonTable } from "@/components/features/comparison-table";
import { MapLegend } from "@/components/features/map-legend";
import { PowerMap } from "@/components/features/power-map";
import { NumberField } from "@/components/ui/number-field";
import { ScrollArea } from "@/components/ui/scroll-area";
import { SelectField } from "@/components/ui/select-field";
import { isOnMap } from "@/lib/chart";
import {
  COMPARISONS,
  FACTS,
  PATTERNS,
  PATTERN_KEYS,
  describeChange,
  parseRatio,
  type BoostState,
  type Pattern,
} from "@/lib/results";

const PATTERN_OPTIONS: readonly { value: Pattern | ""; label: string }[] = [
  { value: "", label: "All six kinds" },
  ...PATTERN_KEYS.map((key) => ({ value: key, label: PATTERNS[key].title })),
];
const STATE_OPTIONS: readonly { value: BoostState; label: string }[] = [
  { value: "default", label: `Boost on (${FACTS.total} changes)` },
  { value: "reduced", label: `Boost off (${FACTS.reducedTotal} changes)` },
];

/** The chart of all comparisons, and a form that places the visitor's own change in it. */
export function PowerExplorer({ children }: { children: ReactNode }) {
  const [pattern, setPattern] = useState<Pattern | "">("");
  const [state, setState] = useState<BoostState>("default");
  const [speedupText, setSpeedupText] = useState("1.5");
  const [powerText, setPowerText] = useState("1.2");

  const speedup = parseRatio(speedupText);
  const power = parseRatio(powerText);
  const own = speedup !== null && power !== null ? { speedup, power } : null;
  const rows = COMPARISONS.filter((row) => row.state === state);
  const listed = rows.filter((row) => pattern === "" || row.pattern === pattern);
  const map = { rows, pattern, own };

  return (
    <div className="grid gap-x-12 gap-y-8 pt-6 pb-14 sm:pt-12 lg:grid-cols-[minmax(0,5fr)_minmax(0,8fr)] lg:grid-rows-[auto_1fr]">
      <div>{children}</div>

      <section
        aria-labelledby="map"
        className="min-w-0 rounded-lg border border-line p-4 sm:p-6 lg:col-start-2 lg:row-span-2 lg:row-start-1"
      >
        <h2 id="map" className="text-lg font-semibold tracking-tight">
          Power against speed
        </h2>
        <p className="mt-1 text-[15px] leading-6 text-quiet">
          Each mark is one code change. Above the diagonal line, the new version uses more energy.
        </p>
        <div className="mt-4 flex flex-wrap gap-x-6 gap-y-3">
          <SelectField
            id="pattern"
            label="Change"
            value={pattern}
            options={PATTERN_OPTIONS}
            onChange={setPattern}
          />
          <SelectField
            id="state"
            label="Processor"
            value={state}
            options={STATE_OPTIONS}
            onChange={setState}
          />
        </div>
        <p className="mt-4 mb-1 text-[13px] text-quiet">Power, new ÷ old</p>
        <PowerMap {...map} width={760} height={500} className="max-sm:hidden" />
        <PowerMap {...map} width={360} height={400} className="sm:hidden" />
        <MapLegend />
        <details className="mt-3">
          <summary className="min-h-10 py-2 text-[15px] text-accent">Show the numbers</summary>
          {listed.length > 0 ? (
            <ScrollArea label="All comparisons in the chart" className="max-h-96">
              <ComparisonTable rows={listed} />
            </ScrollArea>
          ) : (
            <p className="py-2 text-sm text-quiet">This kind was not measured with boost off.</p>
          )}
        </details>
      </section>

      <section aria-labelledby="own" className="border-t border-line pt-6 lg:self-start">
        <h2 id="own" className="text-lg font-semibold tracking-tight">
          Place your own change
        </h2>
        <p className="mt-1 text-[15px] leading-6 text-quiet">
          Energy is power times time, so two numbers decide it. The cross in the chart is your
          change.
        </p>
        <div className="mt-4 flex items-end gap-3">
          <NumberField
            id="speedup"
            label="Speedup"
            value={speedupText}
            invalid={speedup === null}
            describedBy="own-answer"
            onChange={setSpeedupText}
          />
          <NumberField
            id="power"
            label="Power ratio"
            value={powerText}
            invalid={power === null}
            describedBy="own-answer"
            onChange={setPowerText}
          />
        </div>
        <output
          id="own-answer"
          htmlFor="speedup power"
          className="mt-4 block min-h-14 text-xl leading-snug font-semibold tracking-tight"
        >
          {own
            ? describeChange(own.speedup, own.power)
            : "Enter two numbers between 0.01 and 1000."}
        </output>
        {own && !isOnMap(own.speedup, own.power) ? (
          <p className="mt-2 text-sm text-quiet">
            These numbers lie outside the chart, so the cross sits at its edge.
          </p>
        ) : null}
      </section>
    </div>
  );
}
