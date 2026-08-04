/**
 * Turn-by-turn directions from the current inferred menu position to an
 * agenda target — the agenda step, the mirror, and the nav inference are
 * three views of one state; this is the delta between two of them,
 * phrased in the Guidebook's own gesture grammar.
 */
import { MENU_FOREST, type MenuNode } from "./delugeMenuTree";

function nodeAt(path: string[]): MenuNode | undefined {
  let node: MenuNode | undefined = MENU_FOREST[path[0]];
  for (let i = 1; node && i < path.length; i++) {
    node = node.children?.find((c) => c.id === path[i]);
  }
  return node;
}

function entryGesture(root: string): string {
  return root === "SETTINGS"
    ? "[SHIFT] + press (SELECT) — open settings"
    : `press (SELECT) — open the ${root} menu`;
}

function descendStep(path: string[]): string {
  const node = nodeAt(path);
  const label = node ? `${node.name}${node.short ? ` (${node.short})` : ""}` : path[path.length - 1];
  return `turn (SELECT) to ${label} · press (SELECT)`;
}

export function directions(
  active: string[],
  activeInferred: boolean,
  target: string[],
): string[] {
  const steps: string[] = [];
  let depth = 1; // descend from just under the root

  if (activeInferred || active[0] !== target[0]) {
    if (!activeInferred && active.length > 1) {
      steps.push(`press [BACK/UNDO] ×${active.length - 1} — exit the current menu`);
    }
    steps.push(entryGesture(target[0]));
  } else {
    let common = 0;
    while (
      common < active.length &&
      common < target.length &&
      active[common] === target[common]
    ) {
      common++;
    }
    if (active.length > common) {
      steps.push(`press [BACK/UNDO] ×${active.length - common} — back up`);
    }
    depth = common;
    if (common === target.length && active.length === target.length) {
      return ["you're here — set the value, then [BACK/UNDO] out to commit"];
    }
  }

  for (let i = Math.max(depth, 1); i < target.length; i++) {
    steps.push(descendStep(target.slice(0, i + 1)));
  }
  steps.push("set the value · [BACK/UNDO] out to commit");
  return steps;
}
