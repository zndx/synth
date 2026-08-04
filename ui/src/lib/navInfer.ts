/**
 * Infer the device's position across the menu FOREST from the display.
 *
 * The menu system is a forest, one root per context: [SHIFT]+SELECT
 * opens SETTINGS from anywhere; a bare SELECT press opens the context
 * editor root (song master, synth params, …) RESUMED at the last-visited
 * item — so any window can appear at any moment.
 *
 * Primary: exact match of the current 4-glyph window against the
 * firmware-derived short-name index. Windows collide heavily across
 * roots (MSTR exists in SONG, SYNTH, KIT FX, AUDIO), so ambiguous hits
 * resolve to the candidate sharing the longest path prefix with the
 * previous position; with no history, root preference order applies
 * (SONG first — the most common context).
 *
 * Value windows ("ON", "OFF", numbers) hold the previous position.
 * Fallback: longest full menu NAME (≥5 chars) in the marquee text;
 * else song view (name scroll), flagged `inferred`.
 */
import { MENU_FOREST, type MenuNode } from "./delugeMenuTree";

export interface ActivePath {
  path: string[];
  inferred: boolean;
}

const SONG_VIEW: ActivePath = { path: ["SONG"], inferred: true };
const VALUE_WINDOW = /^(ON|OFF|\d{1,4}|)$/;
const ROOT_ORDER = ["SONG", "SYNTH", "KIT FX", "AUDIO", "MIDI/CV", "PERFORM", "SETTINGS"];

const WINDOW_INDEX = new Map<string, string[][]>();
const NAME_INDEX: Array<{ name: string; path: string[] }> = [];

function walk(node: MenuNode, path: string[]): void {
  const here = [...path, node.id];
  if (node.short) {
    const paths = WINDOW_INDEX.get(node.short) ?? [];
    paths.push(here);
    WINDOW_INDEX.set(node.short, paths);
  }
  const upper = node.name.toUpperCase();
  if (upper.length >= 5) NAME_INDEX.push({ name: upper, path: here });
  for (const child of node.children ?? []) walk(child, here);
}
for (const key of ROOT_ORDER) {
  const root = MENU_FOREST[key];
  if (root) walk(root, []);
}

function commonPrefix(a: string[], b: string[]): number {
  let i = 0;
  while (i < a.length && i < b.length && a[i] === b[i]) i++;
  return i;
}

export function inferActivePath(
  marquee: string,
  window: string,
  previous?: ActivePath,
): ActivePath {
  const w = window.toUpperCase().trim();
  const candidates = WINDOW_INDEX.get(w);
  if (candidates?.length) {
    const prev = previous?.inferred === false ? previous.path : [];
    let best = candidates[0];
    let bestScore = -1;
    for (const candidate of candidates) {
      const score = commonPrefix(candidate, prev);
      if (score > bestScore) {
        bestScore = score;
        best = candidate;
      }
    }
    return { path: best, inferred: false };
  }
  if (previous && !previous.inferred && VALUE_WINDOW.test(w)) {
    return previous;
  }
  const t = marquee.toUpperCase();
  let hit: { name: string; path: string[] } | null = null;
  for (const entry of NAME_INDEX) {
    if (t.includes(entry.name) && (!hit || entry.name.length > hit.name.length)) {
      hit = entry;
    }
  }
  if (hit) return { path: hit.path, inferred: false };
  return SONG_VIEW;
}
