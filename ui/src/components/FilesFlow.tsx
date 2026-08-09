import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { ReactNode } from "react";

// The SD card as a you-are-here map — sibling of DelugeNavFlow (same
// visual grammar: card states, flex rows per depth, measured SVG
// connectors) with two differences: the hierarchy is FETCHED from the
// card lazily per level (/api/fs), and the "encoder" is the pointer —
// click a folder to drill, click a file to select it.

type CardState = "active" | "path" | "off";

interface FsEntry {
  name: string;
  dir: boolean;
  size: number;
}

interface Listing {
  entries: FsEntry[];
  survey?: string;
  freshness?: string;
  verified_at?: number;
  error?: string;
  loading?: boolean;
}

const ROOTS = ["KITS", "SAMPLES", "SONGS", "SYNTHS"];
const ROW_CAP = 42; // wrap keeps rows sane; beyond this a +N chip

function fmtSize(n: number): string {
  if (n >= 1 << 20) return `${(n / (1 << 20)).toFixed(1)}M`;
  if (n >= 1 << 10) return `${(n / (1 << 10)).toFixed(0)}K`;
  return `${n}`;
}

function FileCard({
  label, sub, kind, state, onClick,
}: {
  label: string; sub?: string; kind: string; state: CardState;
  onClick?: () => void;
}) {
  const frame =
    state === "active"
      ? "border-2 border-kumo-brand bg-kumo-recessed"
      : state === "path"
        ? "border border-kumo-line bg-kumo-elevated"
        : "border border-kumo-line bg-kumo-base";
  const text =
    state === "active" ? "text-kumo-strong"
      : state === "path" ? "text-kumo-default" : "text-kumo-subtle";
  return (
    <button
      onClick={onClick}
      className={`rounded-md px-2 py-1 text-left cursor-pointer ${frame}`}
      style={{ maxWidth: "11rem", background: "transparent" }}
    >
      <div className={`font-mono text-[11px] whitespace-nowrap overflow-hidden text-ellipsis ${text}`}
        style={{ maxWidth: "10rem" }}>
        {label}
      </div>
      <div className="text-[8px] uppercase tracking-wide text-kumo-inactive whitespace-nowrap">
        {kind}
        {sub ? <span className="ml-1 font-mono normal-case text-kumo-subtle">{sub}</span> : null}
      </div>
    </button>
  );
}

export default function FilesFlow() {
  // Selected path as segments, e.g. ["SAMPLES", "Artists"]. The final
  // segment may be a FILE (leaf selection).
  const [path, setPath] = useState<string[]>([]);
  const [listings, setListings] = useState<Record<string, Listing>>({});
  const [caps, setCaps] = useState<Record<string, number>>({});
  const containerRef = useRef<HTMLDivElement | null>(null);
  const cardRefs = useRef(new Map<string, HTMLDivElement | HTMLButtonElement>());
  const [lines, setLines] = useState<
    Array<{ x1: number; y1: number; x2: number; y2: number; strong: boolean }>
  >([]);

  const fetchListing = (key: string, refresh = false) => {
    setListings((l) => ({ ...l, [key]: { ...(l[key] ?? { entries: [] }), loading: true } }));
    fetch(`/api/fs?path=${encodeURIComponent("/" + key)}${refresh ? "&refresh=1" : ""}`)
      .then((r) => r.json())
      .then((d: Listing & { path: string }) =>
        setListings((l) => ({ ...l, [key]: { ...d, loading: false } })))
      .catch(() =>
        setListings((l) => ({ ...l, [key]: { entries: [], error: "unreachable", loading: false } })));
  };

  // While the engine is verifying the focal listing against the device,
  // poll so confirmation/update lands in the UI without a click.
  useEffect(() => {
    const key = path.join("/");
    if (!key) return;
    const tip = listings[key];
    if (tip?.freshness !== "verifying") return;
    const timer = setInterval(() => fetchListing(key), 4000);
    return () => clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path.join("/"), listings[path.join("/")]?.freshness]);

  // Fetch every directory level on the selected path (roots included).
  useEffect(() => {
    const dirs: string[] = [];
    if (path.length) {
      for (let i = 1; i <= path.length; i++) {
        const key = path.slice(0, i).join("/");
        const parent = listings[path.slice(0, i - 1).join("/")];
        const entry = parent?.entries.find((e) => e.name === path[i - 1]);
        if (i === 1 || entry?.dir) dirs.push(key);
      }
    }
    for (const key of dirs) {
      if (!listings[key]) fetchListing(key);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path.join("/")]);

  // Rows + edges (DelugeNavFlow's technique, click-enabled).
  const rows: Array<{ key: string; items: Array<{ refKey: string; card: ReactNode }> }> = [];
  const edges: Array<{ from: string; to: string; strong: boolean }> = [];

  rows.push({
    key: "roots",
    items: ROOTS.map((root) => ({
      refKey: `d0:${root}`,
      card: (
        <FileCard
          label={root}
          kind="card directory"
          state={path[0] === root ? (path.length === 1 ? "active" : "path") : "off"}
          onClick={() => setPath([root])}
        />
      ),
    })),
  });

  for (let depth = 1; depth <= path.length; depth++) {
    const key = path.slice(0, depth).join("/");
    const listing = listings[key];
    const parentRef = `d${depth - 1}:${path[depth - 1]}`;
    if (!listing) break;
    const selectedChild = path[depth];
    const cap = caps[key] ?? ROW_CAP;
    const entries = listing.entries.slice(0, cap);
    const items = entries.map((e) => {
      const refKey = `d${depth}:${e.name}`;
      const isSel = e.name === selectedChild;
      edges.push({ from: parentRef, to: refKey, strong: isSel });
      return {
        refKey,
        card: (
          <FileCard
            label={e.name}
            sub={e.dir ? undefined : fmtSize(e.size)}
            kind={e.dir ? "folder" : "file"}
            state={isSel ? (depth === path.length - 1 ? "active" : "path") : "off"}
            onClick={() => setPath([...path.slice(0, depth), e.name])}
          />
        ),
      };
    });
    if (listing.entries.length > cap) {
      items.push({
        refKey: `d${depth}:more`,
        card: (
          <FileCard
            label={`+${listing.entries.length - cap} more`}
            kind="show next page"
            state="off"
            onClick={() => setCaps((c) => ({ ...c, [key]: cap + ROW_CAP * 2 }))}
          />
        ),
      });
    }
    if (listing.loading && !listing.entries.length) {
      items.push({
        refKey: `d${depth}:loading`,
        card: <FileCard label="reading card…" kind="smsysex" state="off" />,
      });
    }
    if (listing.error && !listing.entries.length) {
      items.push({
        refKey: `d${depth}:err`,
        card: (
          <FileCard
            label="card busy — retry"
            kind="deferred"
            state="off"
            onClick={() => fetchListing(key, true)}
          />
        ),
      });
    }
    rows.push({ key: `depth-${depth}`, items });
    const sel = listing.entries.find((e) => e.name === selectedChild);
    if (selectedChild && sel && !sel.dir) break; // file leaf ends the walk
  }

  const layoutKey = path.join("/") + "|" + Object.keys(listings).length +
    "|" + Object.values(listings).map((l) => l.entries.length + (l.loading ? "L" : "")).join(",");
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

  const tip = listings[path.join("/")];
  const breadcrumb = "/" + path.join("/");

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
          <div key={row.key} className="flex justify-center gap-2"
            style={{ marginBottom: 28, flexWrap: "wrap", rowGap: 12 }}>
            {row.items.map((item) => (
              <div key={item.refKey}
                ref={(el) => {
                  if (el) cardRefs.current.set(item.refKey, el as unknown as HTMLDivElement);
                  else cardRefs.current.delete(item.refKey);
                }}>
                {item.card}
              </div>
            ))}
          </div>
        ))}
      </div>
      <div className="py-1 text-center text-[11px] text-kumo-subtle">
        {breadcrumb}
        {tip?.survey ? ` · snapshot ${tip.survey}` : ""}
        {tip?.freshness === "verifying" ? " · engine verifying with device ⟳" : ""}
        {tip?.freshness === "confirmed" && tip.verified_at
          ? ` · confirmed live ${new Date(tip.verified_at * 1000).toLocaleTimeString()}` : ""}
        {tip?.freshness === "updated" ? " · updated from device" : ""}
        {tip?.freshness === "device-unreachable" ? " · device busy — snapshot stands" : ""}
        {path.length > 0 && (
          <button className="ml-2 text-kumo-brand" style={{ background: "transparent", border: 0, cursor: "pointer" }}
            onClick={() => fetchListing(path.join("/"), true)}>
            ⟳ refresh
          </button>
        )}
      </div>
      <div className="py-0.5 text-center text-[11px] text-kumo-inactive">
        the SD card over smsysex · click drills in · listings cache 10 min
      </div>
    </div>
  );
}
