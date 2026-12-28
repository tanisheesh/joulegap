"use client";

import { useEffect, useRef, useState, type PointerEvent } from "react";
import { MapFrame } from "@/components/features/map-frame";
import { MapTooltip } from "@/components/features/map-tooltip";
import { MARK_FILL, POWER_RANGE, SPEEDUP_RANGE, logAxis, markPath } from "@/lib/chart";
import { formatRatio, type Comparison, type Pattern } from "@/lib/results";

interface PowerMapProps {
  rows: readonly Comparison[];
  /** Other patterns fade. */
  pattern: Pattern | "";
  /** The change the visitor typed in. */
  own: { speedup: number; power: number } | null;
  width: number;
  height: number;
  className: string;
}

const REACH = 24;

export function PowerMap({ rows, pattern, own, width, height, className }: PowerMapProps) {
  const [active, setActive] = useState<Comparison | null>(null);
  const box = useRef<HTMLDivElement>(null);
  const [left, right, top, bottom] = [44, width - 14, 16, height - 46];
  const x = logAxis(SPEEDUP_RANGE, left, right);
  const y = logAxis(POWER_RANGE, bottom, top);
  const size = width < 500 ? 4.2 : 5;
  const beyond = rows.filter((row) => row.speedup > SPEEDUP_RANGE[1]);
  const isShown = (row: Comparison) => pattern === "" || row.pattern === pattern;
  // The rare verdict is drawn last, on top.
  const ordered = [
    ...rows.filter((row) => row.verdict !== "diverges"),
    ...rows.filter((row) => row.verdict === "diverges"),
  ];
  const selected = active && rows.includes(active) && isShown(active) ? active : null;

  // A finger never hovers, so a tap outside the chart has to close the tooltip.
  useEffect(() => {
    if (!active) return;
    const closeOutside = (event: globalThis.PointerEvent) => {
      if (event.target instanceof Node && !box.current?.contains(event.target)) setActive(null);
    };
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setActive(null);
    };
    document.addEventListener("pointerdown", closeOutside);
    document.addEventListener("keydown", closeOnEscape);
    return () => {
      document.removeEventListener("pointerdown", closeOutside);
      document.removeEventListener("keydown", closeOnEscape);
    };
  }, [active]);

  function pick(event: PointerEvent<SVGSVGElement>) {
    const area = event.currentTarget.getBoundingClientRect();
    const scale = area.width / width;
    let nearest: Comparison | null = null;
    let reach = REACH;
    for (const row of ordered) {
      if (!isShown(row)) continue;
      const distance = Math.hypot(
        x(row.speedup) * scale - (event.clientX - area.left),
        y(row.power) * scale - (event.clientY - area.top),
      );
      if (distance <= reach) {
        reach = distance;
        nearest = row;
      }
    }
    setActive(nearest);
  }

  return (
    <div ref={box} className={`relative ${className}`}>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label="Speedup against power ratio for every comparison. The same numbers are in the table below the chart."
        className="block h-auto w-full touch-pan-y fill-none"
        onPointerMove={pick}
        onPointerDown={pick}
        onPointerLeave={(event) => {
          if (event.pointerType === "mouse") setActive(null);
        }}
      >
        <MapFrame {...{ width, height, x, y, left, right, top, bottom }} />
        {beyond.length > 0 ? (
          <text className="fill-quiet text-[13px]" x={right} y={bottom - 6} textAnchor="end">
            {beyond.length} at the edge, up to{" "}
            {formatRatio(Math.max(...beyond.map((row) => row.speedup)))}
          </text>
        ) : null}
        {ordered.map((row) => (
          <path
            key={`${row.workload}-${row.language}-${row.pattern}-${row.change}-${row.size}`}
            d={markPath(row.verdict, x(row.speedup), y(row.power), size)}
            strokeWidth={row === selected ? 2.5 : 1.25}
            className={`${MARK_FILL[row.verdict]} ${row === selected ? "stroke-ink" : "stroke-page"} ${isShown(row) ? "" : "opacity-10"}`}
          />
        ))}
        {own ? (
          <path
            data-testid="own-change"
            className="stroke-ink"
            strokeWidth={3.5}
            strokeLinecap="round"
            d={`M${x(own.speedup) - 9} ${y(own.power)}h18M${x(own.speedup)} ${y(own.power) - 9}v18`}
          />
        ) : null}
      </svg>
      {selected ? (
        <MapTooltip
          row={selected}
          left={x(selected.speedup) / width}
          top={y(selected.power) / height}
        />
      ) : null}
    </div>
  );
}
