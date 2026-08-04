import { Tag } from "antd";
import { Link } from "react-router-dom";
import { directions } from "../lib/navDirections";
import type { ActivePath } from "../lib/navInfer";

// The focal agenda item, rendered beside the display mirror with
// turn-by-turn guidance computed from the CURRENT inferred menu position
// — the agenda (what's next), the mirror (where you are), and the tree
// (how to get there) as one panel.

export interface AgendaItemDto {
  id: string;
  title: string;
  detail: string;
  kind: string;
  state: string;
  target: string[];
  evidence: string;
}

const STATE_CHIP: Record<string, { color: string; label: string }> = {
  satisfied: { color: "green", label: "✓ satisfied" },
  unverified: { color: "default", label: "◔ unverified" },
  pending: { color: "default", label: "○ pending" },
  blocked: { color: "red", label: "⊘ blocked" },
};

export default function AgendaGuidance({
  item,
  nav,
}: {
  item: AgendaItemDto | null;
  nav: ActivePath;
}) {
  return (
    <div
      className="rounded-md border border-kumo-line bg-kumo-elevated"
      style={{ padding: "12px 16px", maxWidth: 380, minWidth: 280 }}
    >
      <div
        className="text-[8.5px] uppercase tracking-wide text-kumo-inactive"
        style={{ marginBottom: 6 }}
      >
        agenda · current step
      </div>
      {item ? (
        <>
          <div className="text-kumo-strong" style={{ fontSize: 13, marginBottom: 4 }}>
            {item.title}{" "}
            <Tag color={STATE_CHIP[item.state]?.color ?? "default"} style={{ marginLeft: 4 }}>
              {STATE_CHIP[item.state]?.label ?? item.state}
            </Tag>
          </div>
          <ol
            className="font-mono text-kumo-default"
            style={{ fontSize: 11.5, lineHeight: 1.7, paddingLeft: 18, margin: "8px 0" }}
          >
            {directions(nav.path, nav.inferred, item.target).map((step, i) => (
              <li key={i}>{step}</li>
            ))}
          </ol>
          {item.evidence ? (
            <div className="font-mono text-kumo-subtle" style={{ fontSize: 11 }}>
              evidence: {item.evidence}
            </div>
          ) : null}
        </>
      ) : (
        <div className="text-kumo-subtle" style={{ fontSize: 13 }}>
          ✓ agenda clear — all preconditions satisfied
        </div>
      )}
      <div style={{ marginTop: 8 }}>
        <Link to="/agenda" style={{ fontSize: 12 }}>
          open agenda →
        </Link>
      </div>
    </div>
  );
}
