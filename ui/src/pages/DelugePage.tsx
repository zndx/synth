import { Tag, Typography } from "antd";
import { useEffect, useRef, useState } from "react";
import AgendaGuidance, { type AgendaItemDto } from "../components/AgendaGuidance";
import DelugeNavFlow from "../components/DelugeNavFlow";
import SevenSeg from "../components/SevenSeg";
import { inferActivePath } from "../lib/navInfer";
import { MarqueeDecoder } from "../lib/sevenSegFont";
import { useScreenSocket, type ScreenStatus } from "../lib/useScreenSocket";

const { Title } = Typography;

// Live-pill colors: the kumo dark-ramp status hues (success/warning/danger),
// fixed — the pill reads against the display plate in both modes.
const PILL: Record<ScreenStatus, { color: string; label: string }> = {
  open: { color: "#4ec491", label: "live" },
  connecting: { color: "#d99d54", label: "connecting" },
  closed: { color: "#f28881", label: "closed" },
};

/** GET /api/status — only the deluge corner matters here; all optional. */
interface StatusSummary {
  deluge?: { firmware_version?: string };
}

function DelugePage() {
  // This page owns the single /ws/screen subscription.
  const { digits, status } = useScreenSocket();
  const [firmware, setFirmware] = useState<string | null>(null);

  // Client-side semantic decode of the mirror: each frame feeds the
  // marquee decoder; the reassembled text drives the nav-tree inference.
  const decoderRef = useRef(new MarqueeDecoder());
  const [decoded, setDecoded] = useState("");
  const [win, setWin] = useState("");
  const [looping, setLooping] = useState(false);
  useEffect(() => {
    if (digits) {
      decoderRef.current.feed(digits);
      setDecoded(decoderRef.current.text);
      setWin(decoderRef.current.window);
      setLooping(decoderRef.current.isStable);
    }
  }, [digits]);
  const prevNavRef = useRef<ReturnType<typeof inferActivePath> | undefined>(undefined);
  const agendaTargetRef = useRef<string[] | undefined>(undefined);
  const nav = inferActivePath(decoded, win, prevNavRef.current, agendaTargetRef.current);
  prevNavRef.current = nav;

  useEffect(() => {
    fetch("/api/status")
      .then((r) => r.json())
      .then((data: StatusSummary) =>
        setFirmware(data?.deluge?.firmware_version ?? null),
      )
      .catch(() => setFirmware(null));
  }, []);

  // Focal agenda item — guidance renders beside the mirror.
  const [agendaItem, setAgendaItem] = useState<AgendaItemDto | null>(null);
  const loadAgenda = () =>
    fetch("/api/agenda")
      .then((r) => r.json())
      .then((data: { items: AgendaItemDto[]; current: string }) => {
        const item = data.items.find((i) => i.id === data.current) ?? null;
        // The focal target doubles as the nav-inference tiebreak bias.
        agendaTargetRef.current = item && item.state !== "satisfied" ? item.target : undefined;
        setAgendaItem(item);
      })
      .catch(() => {});
  useEffect(() => {
    loadAgenda();
    const timer = setInterval(loadAgenda, 10_000);
    return () => clearInterval(timer);
  }, []);

  // Auto-verify on walk completion: probes are ACTIVE (they send real
  // transport/CC bytes), so never on a timer — but when the inferred
  // position reaches the focal item's target and then backs away, the
  // provisioning walk just finished: fire the probe once, right then.
  const visitedTargetRef = useRef(false);
  const navKey = nav.path.join("/");
  useEffect(() => {
    if (!agendaItem || agendaItem.state === "satisfied") return;
    const atTarget =
      !nav.inferred &&
      nav.path.length >= agendaItem.target.length &&
      agendaItem.target.every((seg, i) => nav.path[i] === seg);
    if (atTarget) {
      visitedTargetRef.current = true;
    } else if (visitedTargetRef.current) {
      visitedTargetRef.current = false;
      fetch(`/api/agenda/${agendaItem.id}/probe`, { method: "POST" })
        .then(loadAgenda)
        .catch(() => {});
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [navKey, agendaItem?.id, agendaItem?.state]);

  const pill = PILL[status];

  return (
    <div
      style={{
        flex: 1,
        display: "flex",
        flexDirection: "column",
        overflow: "hidden",
      }}
    >
      <div
        style={{
          flex: "none",
          display: "flex",
          alignItems: "center",
          gap: 12,
          padding: "8px 8px",
        }}
      >
        <Title level={5} style={{ margin: 0 }}>
          Deluge
        </Title>
        {firmware && <Tag color="blue">{firmware}</Tag>}
        <span
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: 6,
            fontSize: 12,
            color: pill.color,
            border: "1px solid var(--color-kumo-line)",
            borderRadius: 999,
            padding: "2px 10px",
          }}
        >
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: "50%",
              background: pill.color,
            }}
          />
          {pill.label}
        </span>
      </div>
      <div
        style={{
          flex: 1,
          minHeight: 0,
          overflowY: "auto",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 24,
          padding: 16,
        }}
      >
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: 24,
            alignItems: "flex-start",
            justifyContent: "center",
          }}
        >
          <div
            style={{
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              gap: 16,
            }}
          >
            <SevenSeg digits={digits ?? [0, 0, 0, 0]} height={140} />
            <div
              style={{
                fontFamily:
                  "'JetBrains Mono', Menlo, Monaco, Consolas, monospace",
                fontSize: 13,
                letterSpacing: 1,
              }}
            >
              <span
                style={{
                  color: "var(--text-color-kumo-subtle)",
                  marginRight: 10,
                }}
              >
                display reads
              </span>
              <span style={{ color: "var(--text-color-kumo-strong)" }}>
                {decoded || "—"}
              </span>
              {looping && (
                <span
                  style={{
                    color: "var(--text-color-kumo-subtle)",
                    marginLeft: 10,
                    fontSize: 11,
                  }}
                >
                  ⟳ loop
                </span>
              )}
            </div>
          </div>
          <AgendaGuidance item={agendaItem} nav={nav} />
        </div>
        <div className="w-full rounded-md border border-kumo-hairline bg-kumo-base p-2 overflow-x-auto">
          <DelugeNavFlow activePath={nav.path} inferred={nav.inferred} />
        </div>
        <div
          style={{
            border: "1px dashed var(--color-kumo-line)",
            borderRadius: 6,
            padding: "8px 16px",
            color: "var(--text-color-kumo-subtle)",
            fontSize: 12,
          }}
        >
          clip · instrument · memory census &mdash; smsysex, coming
        </div>
      </div>
    </div>
  );
}

export default DelugePage;
