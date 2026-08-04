/**
 * Seven-segment glyph decode — the inverse of the firmware's font tables.
 *
 * Derived: oss-deluge@7922933 src/deluge/hid/display/seven_segment.cpp:61-123
 *
 * Bit map (see SevenSeg.tsx): bit7 is the decimal dot; bits 6..0 are
 * top, top-right, bottom-right, bottom, bottom-left, top-left, middle.
 *
 * The mapping is not injective — the firmware draws some digits and
 * letters with the same segments: 0x5B is both "5" and "S", 0x6D is
 * both "2" and "Z". decodeDigit's preferLetters flag picks which table
 * wins; menu/marquee text is alphabetic, so letters win by default.
 */

/** segment byte → digit, firmware number table. */
export const NUMBERS: Record<number, string> = {
  0x7e: "0",
  0x30: "1",
  0x6d: "2",
  0x79: "3",
  0x33: "4",
  0x5b: "5",
  0x5f: "6",
  0x70: "7",
  0x7f: "8",
  0x7b: "9",
};

/** A..Z segment bytes in firmware-array order. */
const LETTER_SEGS: number[] = [
  0x77, // A
  0x1f, // B
  0x4e, // C
  0x3d, // D
  0x4f, // E
  0x47, // F
  0x5e, // G
  0x37, // H
  0x04, // I
  0x38, // J
  0x57, // K
  0x0e, // L
  0x55, // M
  0x15, // N
  0x1d, // O
  0x67, // P
  0x73, // Q
  0x05, // R
  0x5b, // S
  0x0f, // T
  0x3e, // U
  0x27, // V
  0x5c, // W
  0x49, // X
  0x3b, // Y
  0x6d, // Z
];

/** segment byte → letter. */
export const LETTERS: Record<number, string> = Object.fromEntries(
  LETTER_SEGS.map((seg, i) => [seg, String.fromCharCode(65 + i)] as const),
);

/**
 * Decode one digit byte to a display character. Strips bit7 (the dot);
 * blank → " ", lone middle bar (0x01, the marquee separator) → "·",
 * unknown patterns → "?".
 */
export function decodeDigit(byte: number, preferLetters = true): string {
  const seg = byte & 0x7f; // bit7 is the dot, not part of the glyph
  if (seg === 0) return " ";
  const letter = LETTERS[seg];
  const number = NUMBERS[seg];
  const hit = preferLetters ? (letter ?? number) : (number ?? letter);
  if (hit !== undefined) return hit;
  if (seg === 0x01) return "·";
  return "?";
}

/**
 * Reassembles scrolling marquee text from successive 4-digit frames.
 *
 * The firmware scrolls long strings left one digit at a time, so a new
 * frame whose first three digits equal the previous frame's last three
 * is a scroll step: only its rightmost digit is new text. Anything else
 * is a fresh display, and the buffer resets to that frame's four glyphs.
 */
export class MarqueeDecoder {
  private prev: number[] | null = null;
  private buffer = "";
  private stable: string | null = null;

  feed(digits: number[]): void {
    const prev = this.prev;
    if (
      prev !== null &&
      prev.length === digits.length &&
      prev.every((b, i) => b === digits[i])
    ) {
      return; // identical frame — a refresh, not new content
    }
    const scrolledLeft =
      prev !== null &&
      prev.length === 4 &&
      digits.length === 4 &&
      digits[0] === prev[1] &&
      digits[1] === prev[2] &&
      digits[2] === prev[3];
    if (scrolledLeft) {
      this.buffer += decodeDigit(digits[3]);
      if (this.buffer.length > 160) this.buffer = this.buffer.slice(-160);
      if (this.stable === null) this.tryStabilize();
    } else {
      // Fresh display content — drop the register and any lock.
      this.buffer = digits.map((b) => decodeDigit(b)).join("");
      this.stable = null;
    }
    this.prev = digits.slice();
  }

  /**
   * Linear-shift-register stabilization: a looping marquee repeats with
   * some period p — once the stream's tail contains two full copies of
   * the same p-glyph cycle, lock the canonical single period (rotated to
   * start after the loop's longest separator gap) and hold it while the
   * loop keeps confirming it.
   */
  private tryStabilize(): void {
    const s = this.buffer;
    for (let p = 4; p <= Math.floor(s.length / 2); p++) {
      const tail = s.slice(-2 * p);
      if (tail.slice(0, p) === tail.slice(p)) {
        const period = tail.slice(p);
        this.stable = MarqueeDecoder.canonicalize(period);
        return;
      }
    }
  }

  /** Rotate the cycle so it begins right after its longest run of
   * separators (spaces / the 0x01 mid-dash) — "…LUGE   01·BOA…" becomes
   * "01·BOARDS OF DELUGE". */
  private static canonicalize(period: string): string {
    const doubled = period + period;
    let bestEnd = 0;
    let bestLen = -1;
    let run = 0;
    for (let i = 0; i < doubled.length && i < period.length * 2; i++) {
      if (doubled[i] === " " || doubled[i] === "·") {
        run++;
        if (run > bestLen && i >= period.length - 1) {
          bestLen = run;
          bestEnd = i;
        }
      } else {
        run = 0;
      }
    }
    const start = bestLen > 0 ? (bestEnd + 1) % period.length : 0;
    return doubled.slice(start, start + period.length).trim();
  }

  get text(): string {
    return this.stable ?? this.buffer.slice(-48).trim();
  }

  /** True when the register has locked a repeating cycle. */
  get isStable(): boolean {
    return this.stable !== null;
  }

  /** The current 4-glyph display window — what the 7-seg shows RIGHT NOW.
   * Menu names render as static ≤4-char short names (MenuItem::drawName →
   * setText, no scroll), so nav inference needs the raw window, not just
   * the accumulated marquee. */
  get window(): string {
    return (this.prev ?? []).map((b) => decodeDigit(b)).join("").trim();
  }
}
