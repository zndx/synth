import { useId } from "react";

/**
 * Four-digit seven-segment display, one byte per digit.
 *
 * Segment bit mapping — Derived: oss-deluge@7922933
 * src/deluge/hid/display/seven_segment.cpp:44-58
 *
 *   bit7 0x80  decimal dot (right of digit)
 *   bit6 0x40  top bar
 *   bit5 0x20  top-right
 *   bit4 0x10  bottom-right
 *   bit3 0x08  bottom bar
 *   bit2 0x04  bottom-left
 *   bit1 0x02  top-left
 *   bit0 0x01  middle bar
 */

const DW = 58; // per-digit cell width (viewBox units); dot sits right of the tube
const DH = 100;
const T = 9; // segment thickness
const HT = T / 2;
const LX = 5; // vertical-segment centerlines
const RX = 47;
const TY = 5; // horizontal-segment centerlines
const MY = 50;
const BY = 95;
const G = 2; // corner gap between adjacent segments

/** Classic angular (hexagonal) horizontal segment centered on y. */
function hseg(y: number): string {
  const xa = LX + G;
  const xb = RX - G;
  return [
    `${xa},${y}`,
    `${xa + HT},${y - HT}`,
    `${xb - HT},${y - HT}`,
    `${xb},${y}`,
    `${xb - HT},${y + HT}`,
    `${xa + HT},${y + HT}`,
  ].join(" ");
}

/** Hexagonal vertical segment centered on x, spanning y0..y1. */
function vseg(x: number, y0: number, y1: number): string {
  const ya = y0 + G;
  const yb = y1 - G;
  return [
    `${x},${ya}`,
    `${x + HT},${ya + HT}`,
    `${x + HT},${yb - HT}`,
    `${x},${yb}`,
    `${x - HT},${yb - HT}`,
    `${x - HT},${ya + HT}`,
  ].join(" ");
}

// Index in this array == bit position (bit7, the dot, is a circle below).
const SEGMENTS: string[] = [
  hseg(MY), // bit0 middle
  vseg(LX, TY, MY), // bit1 top-left
  vseg(LX, MY, BY), // bit2 bottom-left
  hseg(BY), // bit3 bottom
  vseg(RX, MY, BY), // bit4 bottom-right
  vseg(RX, TY, MY), // bit5 top-right
  hseg(TY), // bit6 top
];

const LIT = "var(--seg-lit, #ff5a4e)";
const DIM =
  "var(--seg-dim, color-mix(in oklch, var(--text-color-kumo-subtle) 12%, transparent))";

interface SevenSegProps {
  digits: number[];
  height?: number;
}

function SevenSeg({ digits, height = 96 }: SevenSegProps) {
  const glowId = useId(); // unique per instance — avoids filter-id collisions
  const width = (digits.length * DW * height) / DH;

  return (
    <div
      style={{
        display: "inline-block",
        background: "var(--color-kumo-canvas)",
        border: "1px solid var(--color-kumo-line)",
        borderRadius: 8,
        padding: "16px 20px",
        boxShadow: "inset 0 2px 8px rgba(0, 0, 0, 0.45)",
      }}
    >
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${digits.length * DW} ${DH}`}
        role="img"
        aria-label="seven-segment display"
      >
        <defs>
          <filter id={glowId} x="-40%" y="-40%" width="180%" height="180%">
            <feGaussianBlur in="SourceGraphic" stdDeviation="2" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>
        {digits.map((byte, i) => (
          <g key={i} transform={`translate(${i * DW}, 0)`}>
            {SEGMENTS.map((points, bit) => {
              const lit = (byte & (1 << bit)) !== 0;
              return (
                <polygon
                  key={bit}
                  points={points}
                  fill={lit ? LIT : DIM}
                  filter={lit ? `url(#${glowId})` : undefined}
                />
              );
            })}
            <circle
              cx={RX + 7}
              cy={BY}
              r={3.5}
              fill={byte & 0x80 ? LIT : DIM}
              filter={byte & 0x80 ? `url(#${glowId})` : undefined}
            />
          </g>
        ))}
      </svg>
    </div>
  );
}

export default SevenSeg;
