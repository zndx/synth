# Engine proto surface — contract sketch

Status: DRAFT for review (RH). The draft services are in
`src/synth/engine/proto/synth_engine.proto` (syntax-validated, not yet
implemented). Companion: `020417_deluge_sysml_model.md`,
`020419_acp_harness_sessions.md`.

## Principles

- Proto-first ritual: this sketch → ratify → `just proto` → servicers.
- The native package `synth.engine` carries three services on :50351;
  the shared federation face `zndx.engine.v1.Engine` is registered
  beside them (federation law, unchanged).
- **Deluge RPCs are the API realization of the SysML interface defs** —
  one RPC group per interface, so proto and ontology cannot diverge.

## Services

### `SynthEngine` (existing)
`EngineStatus` — extended to report attached-device summary and harness
adapter states (feeds the /status page).

### `Deluge` (new — realizes the three model interfaces)

| RPC | Shape | Realizes / notes |
|---|---|---|
| `DeviceStatus` | unary | identity (VID/PID, firmware version via universal identity request), cable count, connection state |
| `StreamScreen` | server-stream `ScreenFrame` | `ScreenStream` interface; engine owns the ≤2 s re-arm loop; frames carry kind (full/RLE-delta/7seg) + payload |
| `StreamDebugLog` | server-stream | debug console lines (debug builds only) |
| `FsDir` | unary | smsysex `dir` (25 entries/request paged internally) |
| `FsRead` | server-stream `FsChunk` | smsysex `open`+`read`+`close`; engine manages the 4-handle budget |
| `FsWrite` | client-stream → reply | smsysex `open`+`write`+`close` |
| `FsOp` | unary | `delete/mkdir/rename/copy/move/utime` behind one op enum |
| `SendMidi` | unary | raw realtime egress (notes/CC/clock) on cables 1–2 |

Composition ops (LoadSong, clip launch, …) deliberately deferred until
the memory model firms up — they'll be added as realizations of SysML
`action` defs.

### `Harness` (new — ACP session supervision)

| RPC | Shape |
|---|---|
| `ListAdapters` | unary — grok / vibe / claude + readiness (binary present, key present via secretspec, endpoint resolved) |
| `OpenSession` | unary — adapter + workspace → session id (shared with terminal session id) |
| `Prompt` | unary request → server-stream `SessionUpdate` (text deltas, tool events, usage, permission requests) |
| `RespondPermission` | unary — decision for a pending permission request id |
| `SetSessionModel` | unary — model/capability switch (vibe: native; grok: verify) |
| `CloseSession` | unary |

## Streaming topology

```
engine (gRPC server-stream) ──▶ gateway ──▶ WS ──▶ UI
```

- Terminal: `SessionUpdate` → ANSI rendering **in the engine** (atelier
  glyph vocabulary ⚙ ✗ 💭 ◈ ✓) → gateway ring buffer → ghostty WS
  (`{type:"input"|"text"}` frames, unchanged from atelier's contract).
- Screen: `ScreenFrame` → gateway → dedicated WS (binary) → canvas
  component in the embeddings slot.
- Backpressure: server-streams bounded; gateway drops/coalesces screen
  deltas when the WS lags (full-frame resync on reconnect).

## Open questions

1. `FsRead`/`FsWrite` chunk size — bounded by the 1024-byte SysEx cap
   downstream; pick 512-byte payload chunks initially.
2. Does `SendMidi` need a client-stream variant for dense sequences, or
   is realtime egress always engine-originated (clock)? Start unary.
3. Permission-request timeout semantics in `Prompt` streams (see ACP
   note §permissions).
