import { Card, Select, Typography } from "antd";
import type { ReactNode } from "react";

const { Text, Paragraph } = Typography;

// Static skeleton of the aegir Lineup left rail — roots and groups only,
// no backend. Trails land with the sdg-corpora projection.
const ROOT_OPTIONS = [
  { value: "scratch", label: "Scratch" },
  { value: "current", label: "Current" },
  { value: "archive", label: "Archive" },
];

const LENS_ITEMS = ["terms", "schema", "content"];
const STUDIO_ITEMS = ["clips", "instruments", "memory"];

function Group({ title, children }: { title: string; children: ReactNode }) {
  return (
    <>
      <Text
        strong
        style={{
          fontSize: 11,
          color: "var(--text-color-kumo-inactive)",
          letterSpacing: 0.5,
          display: "block",
          marginTop: 16,
        }}
      >
        {title}
      </Text>
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          gap: 2,
          margin: "8px 0 8px",
        }}
      >
        {children}
      </div>
    </>
  );
}

function railItem(label: string) {
  return (
    <span
      key={label}
      style={{
        display: "block",
        padding: "5px 10px",
        borderRadius: 4,
        fontSize: 13,
        color: "var(--text-color-kumo-subtle)",
      }}
    >
      {label}
    </span>
  );
}

function LineupPage() {
  return (
    <div style={{ flex: 1, display: "flex", minHeight: 0, overflow: "hidden" }}>
      <div
        style={{
          flex: "0 0 220px",
          borderRight: "1px solid var(--color-kumo-line)",
          padding: 12,
          overflowY: "auto",
        }}
      >
        <Select
          value="current"
          size="small"
          style={{ width: "100%" }}
          options={ROOT_OPTIONS}
        />
        <Group title="LENS">{LENS_ITEMS.map(railItem)}</Group>
        <Group title="STUDIO">{STUDIO_ITEMS.map(railItem)}</Group>
      </div>
      <div
        style={{
          flex: 1,
          overflow: "hidden",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          padding: 16,
        }}
      >
        <Card title="Lineup" style={{ maxWidth: 520 }}>
          <Paragraph type="secondary" style={{ margin: 0 }}>
            FedWiki-style trails over the studio kasten arrive with the
            sdg-corpora projection. Roots mirror aegir: scratch &rarr; current
            &rarr; archive.
          </Paragraph>
        </Card>
      </div>
    </div>
  );
}

export default LineupPage;
