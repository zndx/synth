import { Button, Tag, Typography } from "antd";
import { useEffect, useState } from "react";
import { isCapturing, startCapture, stopCapture, subscribe } from "../lib/micCapture";

const { Title, Text } = Typography;

/** GET /api/observe/status — the engine's ear (time + spectral stack). */
interface ObserveStatus {
  active: boolean;
  rms: number;
  peak: number;
  onsets_per_minute: number;
  estimated_bpm: number;
  seconds_buffered: number;
  last_chunk_age: number;
  spectral_centroid_hz?: number;
  spectral_rolloff_hz?: number;
  spectral_bandwidth_hz?: number;
  spectral_flatness?: number;
  dominant_hz?: number;
  zcr?: number;
  crest?: number;
  flux?: number;
  band_sub?: number;
  band_bass?: number;
  band_lowmid?: number;
  band_mid?: number;
  band_high?: number;
  band_air?: number;
  harmonic_ratio?: number;
  percussive_ratio?: number;
  bass_onsets_per_minute?: number;
  hat_onsets_per_minute?: number;
  chroma?: number[];
}

const BAND_KEYS = [
  ["sub", "band_sub"],
  ["bass", "band_bass"],
  ["lo-m", "band_lowmid"],
  ["mid", "band_mid"],
  ["high", "band_high"],
  ["air", "band_air"],
] as const;

const CHROMA_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"];

/**
 * Control surface + readout for the room-mic capture singleton
 * (lib/micCapture) — capture itself survives navigation and app
 * switches; this page just starts/stops and displays it.
 */
function ObservePage() {
  const [capturing, setCapturing] = useState(isCapturing());
  const [level, setLevel] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<ObserveStatus | null>(null);

  useEffect(() => {
    const poll = () =>
      fetch("/api/observe/status")
        .then((r) => r.json())
        .then(setStatus)
        .catch(() => setStatus(null));
    poll();
    const timer = setInterval(poll, 2000);
    return () => clearInterval(timer);
  }, []);

  // Capture is a module singleton (lib/micCapture) — it survives route
  // changes; this page is just its control surface and readout.
  useEffect(
    () =>
      subscribe((lvl, on) => {
        setLevel(lvl);
        setCapturing(on);
      }),
    [],
  );

  const start = async () => {
    setError(null);
    try {
      await startCapture();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  };

  const heard = status?.active ?? false;
  const bpm = status?.estimated_bpm ?? 0;

  return (
    <div style={{ padding: 24, display: "flex", flexDirection: "column", gap: 24, alignItems: "center" }}>
      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <Title level={5} style={{ margin: 0 }}>Observe</Title>
        <Tag color={heard ? "green" : "default"}>
          {heard ? "engine hears the room" : "no capture attached"}
        </Tag>
      </div>

      <div style={{ display: "flex", gap: 16, alignItems: "center" }}>
        {capturing ? (
          <Button danger onClick={stopCapture}>Stop mic</Button>
        ) : (
          <Button type="primary" onClick={start}>Share this device's mic</Button>
        )}
        <div
          aria-label="input level"
          style={{
            width: 160, height: 10, borderRadius: 5,
            background: "var(--color-kumo-line)", overflow: "hidden",
          }}
        >
          <div
            style={{
              width: `${Math.min(100, level * 300)}%`, height: "100%",
              background: level > 0.25 ? "#d99d54" : "#4ec491",
              transition: "width 120ms linear",
            }}
          />
        </div>
      </div>
      {error && <Text type="danger">{error}</Text>}

      <div
        style={{
          border: "1px solid var(--color-kumo-line)", borderRadius: 8,
          padding: "20px 32px", textAlign: "center", minWidth: 320,
        }}
      >
        <div style={{ fontSize: 40, fontVariantNumeric: "tabular-nums" }}>
          {heard && bpm > 0 ? `${bpm} BPM` : heard ? "listening…" : "—"}
        </div>
        <Text type="secondary">tempo heard in the room</Text>
        {status && heard && (
          <div style={{ marginTop: 12, fontSize: 13, color: "var(--text-color-kumo-subtle)" }}>
            rms {status.rms.toFixed(3)} · peak {status.peak.toFixed(3)} ·{" "}
            {status.onsets_per_minute} onsets/min · {status.seconds_buffered}s window
          </div>
        )}
      </div>

      {status && heard && status.band_bass !== undefined && (
        <div
          style={{
            border: "1px solid var(--color-kumo-line)", borderRadius: 8,
            padding: "16px 24px", minWidth: 360, maxWidth: 520, width: "100%",
          }}
        >
          <Text type="secondary" style={{ fontSize: 12 }}>spectrum · engine STFT</Text>
          <div style={{ display: "flex", gap: 8, alignItems: "flex-end", height: 72, marginTop: 10 }}>
            {BAND_KEYS.map(([label, key]) => {
              const v = (status[key as keyof ObserveStatus] as number) ?? 0;
              return (
                <div key={label} style={{ flex: 1, textAlign: "center" }}>
                  <div
                    style={{
                      height: Math.max(2, v * 64),
                      background: label === "bass" || label === "sub" ? "#4ec491" : "#6b8cae",
                      borderRadius: 3,
                      margin: "0 auto",
                      width: "70%",
                      transition: "height 200ms linear",
                    }}
                  />
                  <div style={{ fontSize: 10, marginTop: 4, opacity: 0.7 }}>{label}</div>
                  <div style={{ fontSize: 10, fontVariantNumeric: "tabular-nums" }}>
                    {(v * 100).toFixed(0)}
                  </div>
                </div>
              );
            })}
          </div>
          <div style={{ marginTop: 12, fontSize: 12, color: "var(--text-color-kumo-subtle)" }}>
            centroid {status.spectral_centroid_hz?.toFixed(0) ?? "—"} Hz · dom{" "}
            {status.dominant_hz?.toFixed(0) ?? "—"} Hz · flat{" "}
            {status.spectral_flatness?.toFixed(3) ?? "—"} ·{" "}
            harm/perc {(status.harmonic_ratio ?? 0).toFixed(2)}/
            {(status.percussive_ratio ?? 0).toFixed(2)}
          </div>
          <div style={{ marginTop: 4, fontSize: 12, color: "var(--text-color-kumo-subtle)" }}>
            bass onsets {status.bass_onsets_per_minute ?? 0}/min · hat{" "}
            {status.hat_onsets_per_minute ?? 0}/min · crest {status.crest?.toFixed(2) ?? "—"} · flux{" "}
            {status.flux?.toFixed(3) ?? "—"}
          </div>
          {status.chroma && status.chroma.length === 12 && (
            <div style={{ display: "flex", gap: 3, alignItems: "flex-end", height: 36, marginTop: 12 }}>
              {status.chroma.map((c, i) => (
                <div key={CHROMA_NAMES[i]} style={{ flex: 1, textAlign: "center" }}>
                  <div
                    style={{
                      height: Math.max(1, c * 32),
                      background: "#d99d54",
                      borderRadius: 2,
                      opacity: 0.85,
                    }}
                  />
                  <div style={{ fontSize: 9, opacity: 0.65 }}>{CHROMA_NAMES[i]}</div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <FocalAgenda />

      <SampleShelf heard={heard} />

      <Text type="secondary" style={{ maxWidth: 480, textAlign: "center", fontSize: 12 }}>
        Mic constraints disable echo cancellation, noise suppression, and AGC —
        the engine wants the drums, not a phone call. Audio streams to the
        engine; the rolling window persists only when you sample it.
      </Text>
    </div>
  );
}

interface StepDto {
  instruction: string;
  done: boolean;
  items: { kind: string; content: string }[];
}

interface AgendaItemDto {
  id: string;
  title: string;
  detail: string;
  kind: string;
  state: string;
  evidence: string;
  steps: StepDto[];
  current_step: number;
}

const STATE_GLYPH: Record<string, string> = {
  satisfied: "✓", pending: "○", unverified: "◔", blocked: "✗",
};

/** The focal agenda item, Deluge-page style — the ceremony's rail lives
 * wherever the operator is standing. Probe on tap. */
function FocalAgenda() {
  const [item, setItem] = useState<AgendaItemDto | null>(null);
  const [probing, setProbing] = useState(false);
  const load = () =>
    fetch("/api/agenda")
      .then((r) => r.json())
      .then((d: { items: AgendaItemDto[]; current: string }) =>
        setItem(d.items.find((i) => i.id === d.current) ?? null))
      .catch(() => {});
  useEffect(() => {
    load();
    const t = setInterval(load, 5000);
    return () => clearInterval(t);
  }, []);
  if (!item) {
    return (
      <div style={{ border: "1px solid var(--color-kumo-line)", borderRadius: 8,
        padding: "12px 20px", maxWidth: 520, textAlign: "center" }}>
        <Text type="secondary">agenda complete — nothing pending</Text>
      </div>
    );
  }
  const probe = () => {
    setProbing(true);
    fetch(`/api/agenda/${item.id}/probe`, { method: "POST" })
      .then(load)
      .finally(() => setProbing(false));
  };
  return (
    <div style={{ border: "1px solid var(--color-kumo-line)", borderRadius: 8,
      padding: 16, maxWidth: 520, display: "flex", flexDirection: "column", gap: 8 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
        <span style={{ fontSize: 16 }}>{STATE_GLYPH[item.state] ?? "○"}</span>
        <Text strong>{item.title}</Text>
        <span style={{ fontSize: 10, textTransform: "uppercase", letterSpacing: 1,
          color: "var(--text-color-kumo-subtle)" }}>{item.kind}</span>
        <Button size="small" onClick={probe} loading={probing}
          style={{ marginLeft: "auto" }}>
          probe
        </Button>
      </div>
      {item.steps.length > 0 && item.current_step < item.steps.length ? (
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <div style={{ padding: "10px 14px", borderRadius: 6,
            border: "1px solid var(--color-kumo-brand)",
            background: "var(--color-kumo-recessed)" }}>
            <Text strong style={{ fontSize: 14 }}>
              {item.steps[item.current_step].instruction}
            </Text>
            <div style={{ fontSize: 10, color: "var(--text-color-kumo-subtle)",
              marginTop: 2 }}>
              step {item.current_step + 1} of {item.steps.length} — the engine
              observes and advances this when it sees the result
            </div>
            {item.steps[item.current_step].items.map((it, i) => (
              <div key={i} style={{ marginTop: 6, fontSize: 12,
                fontFamily: it.kind === "instruction" ? "monospace" : undefined,
                userSelect: "all", overflowWrap: "anywhere",
                color: "var(--text-color-kumo-strong)" }}>
                {it.content}
              </div>
            ))}
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            {item.steps.map((s, i) => (
              <span key={i} style={{ fontSize: 11,
                color: s.done ? "#4ec491"
                  : i === item.current_step ? "var(--text-color-kumo-strong)"
                  : "var(--text-color-kumo-subtle)" }}>
                {s.done ? "✓" : i === item.current_step ? "▶" : "○"} {i + 1}
              </span>
            ))}
          </div>
        </div>
      ) : (
        <Text type="secondary" style={{ fontSize: 12 }}>{item.detail}</Text>
      )}
      {item.evidence && (
        <Text style={{ fontSize: 12, fontFamily: "monospace",
          color: "var(--text-color-kumo-subtle)" }}>
          {item.evidence}
        </Text>
      )}
    </div>
  );
}

interface RoomSample {
  name: string;
  bytes: number;
}

/** Freeze the engine's rolling 30s window into keepable, playable clips. */
function SampleShelf({ heard }: { heard: boolean }) {
  const [samples, setSamples] = useState<RoomSample[]>([]);
  const [busy, setBusy] = useState(false);

  const load = () =>
    fetch("/api/observe/samples")
      .then((r) => r.json())
      .then((d: { samples: RoomSample[] }) => setSamples(d.samples ?? []))
      .catch(() => {});
  useEffect(() => {
    load();
  }, []);

  const capture = () => {
    setBusy(true);
    fetch("/api/observe/sample", { method: "POST" })
      .then((r) => r.json())
      .then(load)
      .finally(() => setBusy(false));
  };

  return (
    <div
      style={{
        border: "1px solid var(--color-kumo-line)", borderRadius: 8,
        padding: 16, minWidth: 320, maxWidth: 520,
        display: "flex", flexDirection: "column", gap: 12,
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <Button onClick={capture} loading={busy} disabled={!heard}>
          Sample the room (last 30s)
        </Button>
        {!heard && <Text type="secondary" style={{ fontSize: 12 }}>needs a live mic</Text>}
      </div>
      {samples.map((s) => (
        <div key={s.name} style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <audio controls preload="none" src={`/samples/${s.name}`} style={{ height: 32, flex: 1 }} />
          <Text type="secondary" style={{ fontSize: 11, whiteSpace: "nowrap" }}>
            {s.name.replace("room-", "").replace(".wav", "")}
          </Text>
        </div>
      ))}
    </div>
  );
}

export default ObservePage;
