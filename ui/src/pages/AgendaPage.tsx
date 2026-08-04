import { Alert, Button, Space, Steps, Tag, Typography } from "antd";
import { Fragment, useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

const { Title, Paragraph } = Typography;

/** Mirrors the gateway agenda contract (engine FSM over provisioning/work
 * items — cyberphy converge vocabulary). */
interface AgendaItem {
  id: string;
  title: string;
  detail: string;
  kind: "manual" | "auto" | "approval";
  state: "pending" | "satisfied" | "unverified" | "blocked";
  target: string[];
  evidence: string;
}

interface AgendaResponse {
  items: AgendaItem[];
  current: string;
}

const KIND_COLOR: Record<AgendaItem["kind"], string> = {
  manual: "gold",
  auto: "blue",
  approval: "purple",
};

function stateChip(state: AgendaItem["state"]) {
  switch (state) {
    case "satisfied":
      return <Tag color="green">&#10003; satisfied</Tag>;
    case "blocked":
      return <Tag color="red">&#8856; blocked</Tag>;
    case "unverified":
      return <Tag>&#9684; unverified</Tag>;
    case "pending":
      return <Tag>&#9675; pending</Tag>;
  }
}

interface ItemBodyProps {
  item: AgendaItem;
  probing: boolean;
  confirming: boolean;
  onProbe: (id: string) => void;
  onConfirm: (id: string, satisfied: boolean) => void;
}

function ItemBody({ item, probing, confirming, onProbe, onConfirm }: ItemBodyProps) {
  const busy = probing || confirming;
  return (
    <div style={{ paddingBottom: 8 }}>
      <Space size={4} wrap>
        <Tag color={KIND_COLOR[item.kind]}>{item.kind}</Tag>
        {stateChip(item.state)}
      </Space>
      {item.detail && (
        <Paragraph type="secondary" style={{ maxWidth: "70ch", margin: "8px 0 4px" }}>
          {item.detail}
        </Paragraph>
      )}
      {item.target.length > 0 && (
        <div
          style={{
            display: "flex",
            alignItems: "center",
            flexWrap: "wrap",
            gap: 6,
            margin: "6px 0",
          }}
        >
          {item.target.map((segment, i) => (
            <Fragment key={`${i}-${segment}`}>
              {i > 0 && (
                <span
                  className="text-[11px]"
                  style={{ color: "var(--text-color-kumo-inactive)" }}
                >
                  &#9656;
                </span>
              )}
              <span
                className="rounded border border-kumo-line bg-kumo-base px-1.5 py-0.5 font-mono text-[11px]"
                style={{ color: "var(--text-color-kumo-subtle)" }}
              >
                {segment}
              </span>
            </Fragment>
          ))}
          <Link to="/deluge" style={{ fontSize: 11 }}>
            view in nav tree &rarr;
          </Link>
        </div>
      )}
      {item.evidence && (
        <div
          className="font-mono"
          style={{
            fontSize: 12,
            color: "var(--text-color-kumo-subtle)",
            margin: "4px 0",
          }}
        >
          evidence: {item.evidence}
        </div>
      )}
      <Space style={{ marginTop: 8 }}>
        <Button
          size="small"
          loading={probing}
          disabled={busy && !probing}
          onClick={() => onProbe(item.id)}
        >
          Verify
        </Button>
        {item.kind === "manual" && item.state !== "satisfied" && (
          <Button
            size="small"
            type="primary"
            ghost
            loading={confirming}
            disabled={busy && !confirming}
            onClick={() => onConfirm(item.id, true)}
          >
            Mark done
          </Button>
        )}
        {item.kind === "manual" && item.state === "satisfied" && (
          <Button
            size="small"
            type="text"
            loading={confirming}
            disabled={busy && !confirming}
            onClick={() => onConfirm(item.id, false)}
          >
            undo
          </Button>
        )}
      </Space>
    </div>
  );
}

function AgendaPage() {
  const [agenda, setAgenda] = useState<AgendaResponse | null>(null);
  const [unreachable, setUnreachable] = useState(false);
  const [probing, setProbing] = useState<string | null>(null);
  const [confirming, setConfirming] = useState<string | null>(null);

  // Fetch failures keep last data — only the unreachable note flips.
  const fetchAgenda = useCallback(async () => {
    try {
      const r = await fetch("/api/agenda");
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const data = (await r.json()) as AgendaResponse;
      setAgenda(data);
      setUnreachable(false);
    } catch {
      setUnreachable(true);
    }
  }, []);

  useEffect(() => {
    void fetchAgenda();
    const interval = setInterval(() => void fetchAgenda(), 10_000);
    return () => clearInterval(interval);
  }, [fetchAgenda]);

  // Detection probe can take ~15s — the Verify button carries the wait.
  // Re-fetch the list afterwards so `current` advances.
  const probe = useCallback(
    async (id: string) => {
      setProbing(id);
      try {
        const r = await fetch(`/api/agenda/${encodeURIComponent(id)}/probe`, {
          method: "POST",
        });
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        await fetchAgenda();
      } catch {
        setUnreachable(true);
      } finally {
        setProbing(null);
      }
    },
    [fetchAgenda],
  );

  const confirm = useCallback(
    async (id: string, satisfied: boolean) => {
      setConfirming(id);
      try {
        const r = await fetch(
          `/api/agenda/${encodeURIComponent(id)}/confirm?satisfied=${satisfied}`,
          { method: "POST" },
        );
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        await fetchAgenda();
      } catch {
        setUnreachable(true);
      } finally {
        setConfirming(null);
      }
    },
    [fetchAgenda],
  );

  const items = agenda?.items ?? [];
  const currentIndex = items.findIndex((item) => item.id === agenda?.current);
  const allSatisfied =
    items.length > 0 && items.every((item) => item.state === "satisfied");

  const stepStatus = (
    item: AgendaItem,
  ): "finish" | "error" | "process" | "wait" => {
    if (item.state === "satisfied") return "finish";
    if (item.state === "blocked") return "error";
    if (item.id === agenda?.current) return "process";
    return "wait";
  };

  return (
    <>
      <Title level={2}>Agenda</Title>
      <Paragraph type="secondary">
        Sequential provisioning and work items &mdash; the engine detects and
        verifies; manual items are yours.
      </Paragraph>

      {unreachable && (
        <div
          style={{
            fontSize: 12,
            color: "var(--text-color-kumo-inactive)",
            marginBottom: 12,
          }}
        >
          engine unreachable{items.length > 0 ? " — showing last known agenda" : ""}
        </div>
      )}

      {allSatisfied && (
        <Alert
          type="success"
          showIcon
          message="Agenda clear — all preconditions satisfied."
          style={{ marginBottom: 16 }}
        />
      )}

      {items.length > 0 && (
        <Steps
          direction="vertical"
          current={currentIndex >= 0 ? currentIndex : undefined}
          style={{ marginTop: 8, maxWidth: 820 }}
          items={items.map((item) => ({
            title: item.title,
            status: stepStatus(item),
            description: (
              <ItemBody
                item={item}
                probing={probing === item.id}
                confirming={confirming === item.id}
                onProbe={(id) => void probe(id)}
                onConfirm={(id, satisfied) => void confirm(id, satisfied)}
              />
            ),
          }))}
        />
      )}
    </>
  );
}

export default AgendaPage;
