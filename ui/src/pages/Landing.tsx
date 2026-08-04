import { Card, Col, Row, Statistic, Tag, Typography } from "antd";
import {
  CodeOutlined,
  ControlOutlined,
  NodeIndexOutlined,
  OrderedListOutlined,
} from "@ant-design/icons";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

const { Title, Paragraph } = Typography;

/** GET /api/status — every field optional so a partial gateway tolerates. */
interface StatusSummary {
  engine?: { connected?: boolean; version?: string; project?: string };
  deluge?: {
    connected?: boolean;
    firmware_version?: string;
    cables?: number;
    display?: string;
  };
}

function Landing() {
  const [status, setStatus] = useState<StatusSummary | null>(null);
  const [agendaOpen, setAgendaOpen] = useState<number | null>(null);

  useEffect(() => {
    // One-shot, tolerant: the tag simply stays absent if the gateway or
    // agenda surface isn't up yet.
    fetch("/api/agenda")
      .then((r) => r.json())
      .then((data: { items?: { state?: string }[] }) =>
        setAgendaOpen(
          (data.items ?? []).filter((i) => i.state !== "satisfied").length,
        ),
      )
      .catch(() => setAgendaOpen(null));
  }, []);

  useEffect(() => {
    // Poll /api/status so a transient first-load failure (Vite up before
    // the gateway, gRPC slow to bind) recovers without a manual refresh
    // (atelier Landing precedent, same 5s cadence).
    const fetchStatus = () =>
      fetch("/api/status")
        .then((r) => r.json())
        .then((data: StatusSummary) => setStatus(data))
        .catch(() => setStatus(null));
    fetchStatus();
    const interval = setInterval(fetchStatus, 5000);
    return () => clearInterval(interval);
  }, []);

  const engine = status?.engine;
  const deluge = status?.deluge;

  return (
    <>
      <Title level={2}>Synth</Title>
      <Paragraph type="secondary">
        Federated studio engine &mdash; Deluge, ensemble, and observers.
      </Paragraph>

      <Row gutter={[16, 16]} style={{ marginTop: 24 }}>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="Engine"
              value={engine?.connected ? "online" : "offline"}
              valueStyle={{
                color: engine?.connected
                  ? "var(--text-color-kumo-success)"
                  : "var(--text-color-kumo-danger)",
              }}
            />
            {engine?.version && (
              <Tag color="blue" style={{ marginTop: 8 }}>
                v{engine.version}
              </Tag>
            )}
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="Deluge"
              value={deluge?.firmware_version ?? "offline"}
              prefix={<ControlOutlined />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic title="Display" value="7-seg" />
            {deluge?.cables != null && (
              <div
                style={{
                  marginTop: 4,
                  fontSize: 12,
                  color: "var(--text-color-kumo-subtle)",
                }}
              >
                {deluge.cables} cables
              </div>
            )}
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic title="Observers" value="—" />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 24 }}>
        <Col xs={24} md={12} lg={8}>
          <Link to="/agenda">
            <Card
              title="Agenda"
              extra={<OrderedListOutlined />}
              hoverable
              style={{ height: "100%" }}
            >
              <Paragraph type="secondary">
                Sequential FSM over provisioning and work items.
              </Paragraph>
              {agendaOpen != null && (
                <Tag color="gold" style={{ marginTop: 8 }}>
                  {agendaOpen} open
                </Tag>
              )}
            </Card>
          </Link>
        </Col>
        <Col xs={24} md={12} lg={8}>
          <Link to="/deluge">
            <Card
              title="Deluge"
              extra={<ControlOutlined />}
              hoverable
              style={{ height: "100%" }}
            >
              <Paragraph type="secondary">
                Live display mirror and device control.
              </Paragraph>
              {deluge?.firmware_version && (
                <Tag color="blue" style={{ marginTop: 8 }}>
                  {deluge.firmware_version}
                </Tag>
              )}
            </Card>
          </Link>
        </Col>
        <Col xs={24} md={12} lg={8}>
          <Link to="/terminal">
            <Card
              title="Terminal"
              extra={<CodeOutlined />}
              hoverable
              style={{ height: "100%" }}
            >
              <Paragraph type="secondary">
                ghostty web terminal with ACP agent harness.
              </Paragraph>
              <Tag color="blue" style={{ marginTop: 8 }}>
                Preview
              </Tag>
            </Card>
          </Link>
        </Col>
        <Col xs={24} md={12} lg={8}>
          <Link to="/lineup">
            <Card
              title="Lineup"
              extra={<NodeIndexOutlined />}
              hoverable
              style={{ height: "100%" }}
            >
              <Paragraph type="secondary">
                Faceted trails over the studio kasten &mdash; scratch &rarr;
                current &rarr; archive.
              </Paragraph>
              <Tag color="blue" style={{ marginTop: 8 }}>
                Preview
              </Tag>
            </Card>
          </Link>
        </Col>
      </Row>
    </>
  );
}

export default Landing;
