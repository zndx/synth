# Multi-client observers — web app design addendum

Status: DRAFT for review (RH). Extends `020419_acp_harness_sessions.md`
and the gateway contract. Requirement (RH, 2026-08-04): multiple client
web-app devices concurrently in the same room — iPad (Brave/WebKit),
laptop, cellphone — with the iPad's mic and rear camera as room sensors
pointed at the Deluge and server.

## Client identity and registration

- Each browser client mints a persistent **client-device id**
  (localStorage, same convention as the terminal session id) and
  self-registers with the gateway on connect: device class, declared
  capabilities (mic / camera / control), user-agent.
- Registration materializes the client as a **named individual in the
  rig model** — observer nodes join `sdg:StudioRig` via `sdg:contains`,
  typed by the census classes: `sdg:TabletComputer` /
  `sdg:LaptopComputer` (⊑ `cco:ont00000420` Computer),
  `sdg:Smartphone` (⊑ `cco:ont00000057` Mobile Telephone); camera parts
  reuse `cco:ont00000199` (Camera); mics are `sdg:Microphone`
  (⊑ `cco:ont00000736` Transducer). The UI's device list and the
  ontology's individuals stay one structure.

## Roles per client (capability-gated, same UI)

| Role | What it gets | Notes |
|---|---|---|
| Monitor | screen-mirror WS, status, lineup, session streams | default for every client |
| Sensor | upstream mic (Opus chunks over WS) and/or camera (stills first) | opt-in per device; getUserMedia consent stays per-client |
| Control | terminal input, MIDI-triggering surfaces, settings PATCH | see arbitration below |

## Fan-out and arbitration

- **Downstream fan-out is already the house shape**: the atelier
  terminal session store (ring buffer + `attach()` replay, emit fan-out)
  generalizes — screen frames, session updates, and status events
  broadcast to N attached clients; sensors are per-client upstream only.
- **Control arbitration**: multiple control-capable clients need a
  policy. Adopt an advisory **control-focus lease** (the
  `/tmp/zndx-gpu-leases` instinct, applied to UI focus): one client
  holds the writable lease per surface (terminal, settings, MIDI
  triggers); others see live state and a "take control" affordance.
  No hard lockout — advisory + visible holder, consistent with house
  co-tenancy doctrine.
- Sensor streams are engine-side fused (level meter, event-correlation
  for closed-loop verification: MIDI note out → room mic confirms).

## Secure context (hard gate)

`getUserMedia` requires HTTPS on non-localhost — and iPad Brave is
WebKit, no exceptions. Gateway must serve TLS on the LAN:

- Precedent: aegir's caddy service — add caddy with a local CA to synth
  devenv; clients trust the CA once per device. (Alternative:
  cloudflared, atelier precedent, but that leaves the LAN.)
- Same TLS requirement conveniently covers the ghostty WS and any
  future WebRTC upgrade path for lower-latency audio monitoring.

## Proto / gateway impact

- Gateway session registry gains a `client_device` dimension
  (device id, class, capabilities, roles, lease holdings).
- `SynthEngine.EngineStatus` / status page list connected observers.
- New gateway ingest endpoint for sensor chunks (WS), engine-side
  `Monitor` service to follow in the proto once the sensor path is
  proven — deliberately NOT in the draft proto yet (one live client
  first, then ratify the RPC shape).

## Open questions

1. Opus-over-WS vs WebRTC for the mic path — start MediaRecorder/WS
   (monitoring-grade latency), revisit WebRTC only if needed.
2. Camera cadence: stills-on-interval vs live video — start stills.
3. Whether control-focus leases persist across reconnects (probably:
   lease bound to client-device id, TTL'd).
