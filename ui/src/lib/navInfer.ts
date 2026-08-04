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
  bias?: string[],
): ActivePath {
  const w = window.toUpperCase().trim();
  const candidates = WINDOW_INDEX.get(w);
  if (candidates?.length) {
    // The device is a one-gesture machine: from a position you can reach
    // a SIBLING (turn), a CHILD (press), the PARENT (back), or a LEVEL-1
    // ENTRY of any root (click / shift-click — menus enter at the first
    // level, editor roots resumed at the last-visited sibling). Rank:
    // 1) one-gesture reachability, 2) nearest branch to the previous
    // position, 3) the guidance bias (focal agenda target — resolves
    // e.g. "MIDI" = SETTINGS>MIDI vs the song editor's "Midi Learn"),
    // 4) root preference order. Unreachable depths only win when nothing
    // reachable matches (best-effort re-orientation).
    const prev = previous?.inferred === false ? previous.path : [];
    const aim = bias ?? [];
    const sameSeq = (a: string[], b: string[]) =>
      a.length === b.length && a.every((seg, i) => seg === b[i]);
    const reachable = (candidate: string[]): boolean => {
      if (candidate.length === 2) return true; // fresh entry at level 1
      if (!prev.length) return false;
      if (sameSeq(candidate.slice(0, -1), prev.slice(0, -1))) return true; // sibling
      if (sameSeq(candidate.slice(0, -1), prev)) return true; // child
      if (sameSeq(candidate, prev.slice(0, -1))) return true; // parent
      return false;
    };
    let best = candidates[0];
    let bestScore = -1;
    for (const candidate of candidates) {
      const score =
        (reachable(candidate) ? 1_000_000 : 0) +
        commonPrefix(candidate, prev) * 100 +
        commonPrefix(candidate, aim);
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
