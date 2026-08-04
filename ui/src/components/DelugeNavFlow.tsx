import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { ReactNode } from "react";

// The Deluge menu FOREST as a top-down you-are-here map.
//
// Layout is OURS: deterministic flex rows (roots → level by level →
// children preview) with an SVG connector overlay measured from our own
// refs. kumo Flow's measured positioning never engaged in this app
// (nodes fell back to static stacking) — after pinning 2.8.0 and
// matching aegir's composition exactly, we stopped depending on the
// black box. Visual language stays keiretsu/kumo; the layout engine is
// ~80 lines we control. Swap back if kumo Flow matures.
//
// Derived tree: delugeMenuTree.ts (GENERATED, 616 nodes / 7 roots).
import { MENU_FOREST, type MenuNode } from "../lib/delugeMenuTree";

type CardState = "active" | "path" | "off";

function NavCard({
  label,
  sub,
  kind,
  state,
}: {
  label: string;
  sub?: string;
  kind: string;
  state: CardState;
}) {
  const frame =
    state === "active"
      ? "border-2 border-kumo-brand bg-kumo-recessed"
      : state === "path"
        ? "border border-kumo-line bg-kumo-elevated"
        : "border border-kumo-line bg-kumo-base";
  const text =
    state === "active"
      ? "text-kumo-strong"
      : state === "path"
        ? "text-kumo-default"
        : "text-kumo-subtle";
  return (
    <div className={`rounded-md px-2 py-1 text-left ${frame}`} style={{ maxWidth: "11rem" }}>
      <div className={`font-mono text-[11px] whitespace-nowrap ${text}`}>{label}</div>
      <div className="text-[8px] uppercase tracking-wide text-kumo-inactive whitespace-nowrap">
        {kind}
        {sub ? <span className="ml-1 font-mono normal-case text-kumo-subtle">{sub}</span> : null}
      </div>
    </div>
  );
}

function resolveChain(activePath: string[]): MenuNode[] {
  const root = MENU_FOREST[activePath[0]];
  if (!root) return [];
  const chain: MenuNode[] = [root];
  let node: MenuNode = root;
  for (let i = 1; i < activePath.length; i++) {
    const next = node.children?.find((c) => c.id === activePath[i]);
    if (!next) break;
    chain.push(next);
    node = next;
  }
  return chain;
}

interface Edge {
  from: string;
  to: string;
  strong: boolean;
}

export interface DelugeNavFlowProps {
  activePath: string[];
  inferred: boolean;
}

export default function DelugeNavFlow({ activePath, inferred }: DelugeNavFlowProps) {
  const chain = resolveChain(activePath);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const cardRefs = useRef(new Map<string, HTMLDivElement>());
  const [lines, setLines] = useState<
    Array<{ x1: number; y1: number; x2: number; y2: number; strong: boolean }>
  >([]);

  // Rows + the edge list, computed from the chain.
  const rows: Array<{ key: string; items: Array<{ refKey: string; card: ReactNode }> }> = [];
  const edges: Edge[] = [];

  const rootRow = Object.keys(MENU_FOREST).map((rootKey) => {
    const state: CardState =
      activePath[0] === rootKey ? (chain.length === 1 && !inferred ? "active" : "path") : "off";
    return {
      refKey: `root:${rootKey}`,
      card: (
        <NavCard
          label={rootKey}
          sub={rootKey === "SETTINGS" ? "⇧+SELECT" : "SELECT"}
          kind="context"
          state={state}
        />
      ),
    };
  });
  rows.push({ key: "roots", items: rootRow });

  let parentRefKey = `root:${activePath[0]}`;
  for (let d = 0; d < chain.length - 1; d++) {
    const parent = chain[d];
    const selected = chain[d + 1];
    const last = d === chain.length - 2;
    const rowKey = `level-${d}`;
    const items = (parent.children ?? []).map((child) => {
      const refKey = `${rowKey}:${child.id}`;
      const isSelected = child.id === selected.id;
      edges.push({ from: parentRefKey, to: refKey, strong: isSelected });
      return {
        refKey,
        card: (
          <NavCard
            label={child.name}
            sub={child.short}
            kind={child.dynamic ? "menu · dynamic" : child.children ? "menu" : "setting"}
            state={isSelected ? (last ? "active" : "path") : "off"}
          />
        ),
      };
    });
    rows.push({ key: rowKey, items });
    parentRefKey = `${rowKey}:${selected.id}`;
  }

  const deepest = chain[chain.length - 1];
  if (deepest?.children?.length) {
    const items = deepest.children.map((child) => {
      const refKey = `preview:${child.id}`;
      edges.push({ from: parentRefKey, to: refKey, strong: false });
      return {
        refKey,
        card: (
          <NavCard
            label={child.name}
            sub={child.short}
            kind={child.children ? "menu" : "setting"}
            state="off"
          />
        ),
      };
    });
    rows.push({ key: "preview", items });
  }

  const layoutKey = activePath.join("/") + "|" + String(inferred);
  useLayoutEffect(() => {
    const container = containerRef.current;
    if (!container) return;
    const measure = () => {
      const base = container.getBoundingClientRect();
      const next: typeof lines = [];
      for (const edge of edges) {
        const from = cardRefs.current.get(edge.from);
        const to = cardRefs.current.get(edge.to);
        if (!from || !to) continue;
        const a = from.getBoundingClientRect();
        const b = to.getBoundingClientRect();
        next.push({
          x1: a.left + a.width / 2 - base.left,
          y1: a.bottom - base.top,
          x2: b.left + b.width / 2 - base.left,
          y2: b.top - base.top,
          strong: edge.strong,
        });
      }
      setLines(next);
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(container);
    return () => observer.disconnect();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [layoutKey]);

  useEffect(() => {
    cardRefs.current = new Map(
      [...cardRefs.current].filter(([, el]) => el.isConnected),
    );
  }, [layoutKey]);

  return (
    <div>
      <div ref={containerRef} className="relative" style={{ padding: "8px 4px" }}>
        <svg className="absolute inset-0 pointer-events-none" style={{ width: "100%", height: "100%" }}>
          {lines.map((l, i) => (
            <path
              key={i}
              d={`M ${l.x1} ${l.y1} C ${l.x1} ${(l.y1 + l.y2) / 2}, ${l.x2} ${(l.y1 + l.y2) / 2}, ${l.x2} ${l.y2}`}
              fill="none"
              stroke={l.strong ? "var(--color-kumo-brand)" : "var(--color-kumo-line)"}
              strokeWidth={l.strong ? 1.5 : 1}
            />
          ))}
        </svg>
        {rows.map((row) => (
          <div
            key={row.key}
            className="flex justify-center gap-2"
            style={{ marginBottom: 28, flexWrap: "wrap", rowGap: 12 }}
          >
            {row.items.map((item) => (
              <div
                key={item.refKey}
                ref={(el) => {
                  if (el) cardRefs.current.set(item.refKey, el);
                  else cardRefs.current.delete(item.refKey);
                }}
              >
                {item.card}
              </div>
            ))}
          </div>
        ))}
      </div>
      <div className="py-1 text-center text-[11px] text-kumo-subtle">
        [SHIFT] + press (SELECT) opens settings · turn (SELECT) scrolls ·
        press (SELECT) drills in · [BACK/UNDO] backs out — editor menus
        resume at the last-visited item
      </div>
      <div className="py-0.5 text-center text-[11px] text-kumo-inactive">
        {inferred
          ? "song view · inferred from name scroll"
          : "position matched from display text"}
        {" · firmware-derived forest (616 nodes / 7 roots)"}
      </div>
    </div>
  );
}
