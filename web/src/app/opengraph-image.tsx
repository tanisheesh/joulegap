import { ImageResponse } from "next/og";
import { MARK_FILL, POWER_RANGE, SPEEDUP_RANGE, logAxis, markPath } from "@/lib/chart";
import { MAIN_COMPARISONS } from "@/lib/results";
import { SITE_NAME, SITE_URL, TAGLINE } from "@/lib/site";

export const alt = `${SITE_NAME}: ${TAGLINE} A chart of speedup against power for ${MAIN_COMPARISONS.length} code changes.`;
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

const COLOURS: Record<string, string> = {
  "fill-blue": "#4c97ec",
  "fill-orange": "#f07a41",
  "fill-gray": "#8c99a5",
};
const x = logAxis(SPEEDUP_RANGE, 10, 570);
const y = logAxis(POWER_RANGE, 470, 10);
const ROWS = [...MAIN_COMPARISONS].sort(
  (a, b) => Number(a.verdict === "diverges") - Number(b.verdict === "diverges"),
);

export default function OpengraphImage() {
  return new ImageResponse(
    <div
      style={{
        width: "100%",
        height: "100%",
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center",
        padding: "0 56px 0 72px",
        backgroundColor: "#0f161d",
        color: "#e7edf2",
      }}
    >
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          width: 470,
          height: 486,
        }}
      >
        <div style={{ display: "flex", fontSize: 34, color: "#78b2f5" }}>{SITE_NAME}</div>
        <div style={{ display: "flex", fontSize: 72, lineHeight: 1.08, letterSpacing: -2 }}>
          {TAGLINE}
        </div>
        <div style={{ display: "flex", flexDirection: "column", fontSize: 26, color: "#a0adb8" }}>
          <div style={{ display: "flex", color: "#78b2f5" }}>{new URL(SITE_URL).host}</div>
          <div style={{ display: "flex" }}>by Tanish Poddar</div>
        </div>
      </div>
      <svg width="580" height="480" viewBox="0 0 580 480">
        <path d={`M${x(1)} ${y(1)}L${x(3.2)} 10H${x(1)}Z`} fill="#432a1f" />
        <path d={`M${x(0.85)} 470L${x(3.2)} 10`} stroke="#e7edf2" strokeWidth="2.5" />
        <path d={`M${x(1)} 10V470`} stroke="#8c99a5" strokeWidth="1.5" />
        {ROWS.map((row, index) => (
          <path
            key={index}
            d={markPath(row.verdict, x(row.speedup), y(row.power), 8)}
            fill={COLOURS[MARK_FILL[row.verdict]]}
            stroke="#0f161d"
            strokeWidth="2"
          />
        ))}
      </svg>
    </div>,
    size,
  );
}
