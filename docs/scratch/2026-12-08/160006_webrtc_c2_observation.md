# WebRTC for observing command and control

**2026-12-08.** Morning state of synth versus AgentRTC
(`~/local/src/wxs/signals-plugins/`), and the path for a WebRTC
observation session in this repo.

## Synth on trunk

`trunk` == `origin/trunk` at `60b65d3` (2026-10-12): pin
`components/signals-protocol` to `09e234a`. Last feature commits are
2026-08-10 (spectral ear, multi-voice arrange). Version `0.1.0`.

Shipped closed loop, from the 2026-08-09 performance note:

- Composer: groove JSON → donor song XML → SD card → browser load → play.
  SONG1011 locked the room at 117.9 BPM against a composed 116.
- Command: `Deluge.Hid` (buttons, pads, encoders; firmware
  `rch/smsysex-diag`), `Transport` clock leader + pattern data,
  `SendMidi` on cables 1–2, `Fs*` / atlas-first `CardListing`.
- Perception: `StreamScreen` is 7-seg only (polled, fanned out on
  `/ws/screen`). `DisplayWatcher` advances the agenda from that tail.
  `ObserveAudio` is PCM16 mono at 16 kHz over `/ws/observe` →
  `RoomObserver` (STFT, mel, chroma, HPSS, onset BPM). AEC / noise
  suppression / AGC are off in `micCapture.ts` so the drums survive.
- Belief: Procedure → Step → Item, calibration ledger (Brier),
  transition ledger. Federation face is `Status` only
  (`capability=deluge` when the card is present). `Complete` /
  `Remediate` stay unimplemented. `Harness` is in the proto and the
  generated stubs; `serve()` does not register it.

Gateway `:8391`, Caddy TLS `:8392` (getUserMedia on iPad Brave).
UI: Landing, Deluge, Files, Observe, Agenda, Lineup, Terminal.

Uncommitted, not part of this picture: `bin/arrange_song.py` (neutral
clip `soundParams` so grafted voices do not inherit the SONG1001
noise floor), `devenv.nix` (`services.varnish.enable`), two Aug 9
session logs at the repo root.

Tests that exist: `tests/test_config.py`, `tests/test_transport.py`,
`features/config.feature`. The live loop is ahead of the hermetic suite.

## AgentRTC, for comparison

`signals-plugins` `trunk` at `0a24454` (2026-11-02), in sync with
origin. AgentRTC is the `hsengine` sidecar (`python -m hsengine`,
gRPC `:50651`), not a `plugin.yaml` kind. The Listen tab
(`plugins/signals-listen`) is the browser peer.

Signaling is engine-local and explicit about the boundary:

```
rpc WebRtcOffer(WebRtcOfferRequest) returns (WebRtcOfferReply);
rpc WebRtcHangup / WebRtcUserText / WebRtcInterrupt
```

`signals-protocol` `keyframe.md` says the same thing from the other
side: `Engine/Render` is a still; duplex audio/video is not
`zndx.engine.v1`.

One `aiortc` `RTCPeerConnection` per Connect (`webrtc_session.py`):

| Direction | What rides it |
|---|---|
| Out video | Looping clip (`HERMES_WEBRTC_VIDEO` or `demo.mp4`), captions and activity painted on, or a headless Chromium CDP screencast of HoloViews (`webrtc_viz.py`, `signals-holoviews`) |
| Out audio | TTS speech mix (`webrtc_mix.py`). Clip soundtrack is dropped |
| In audio | Laptop mic → STT (`webrtc_stt.py`) → the turn path |
| Control | Typed text and interrupt are gRPC, not media |

A Connect is a Hermes session (`source=agent-rtc`) plus three named
bots: Ripley speaks, Bishop invents, Vasquez glances the compositor.
Seventeen `webrtc_*.py` modules and a matching test file each. ICE is
host plus Google STUN. No TURN. The thing being observed is an agent
talking over a viz, so the video track is a screen of that viz.

## What to borrow

The session shape, not the agent.

- Native proto RPC for SDP, implemented in the engine, bridged by the
  gateway. Same doctrine as `/ws/observe` → `Observe.ObserveAudio`.
- One hub, one peer per browser, `session_id` on the answer.
- Hangup on `failed` / `closed`.
- Hermetic aiortc loopback tests before any Deluge is in the loop.
- Stay off `zndx.engine.v1`.

Leave these in hsengine: moshi STT/TTS, Ripley/Bishop/Vasquez,
Chromium CDP, the Mistral preprint gate, token-metered Imagine.

## Path in this repo

The 2026-08-04 observer note left WebRTC as an upgrade if PCM-over-WS
latency was not enough. The 2026-08-09 session showed the ear is
enough to score a performance. The gap for command-and-control
iteration is correlation, not sample rate. A HID experiment is still
four surfaces: `/ws/screen`, `/api/observe/status`, `synth-cli deluge
hid`, and the physical panel. WebRTC should bind those into one
`session_id` that can land on the observation ledger.

1. **Data channel first.** `SynthEngine.WebRtcOffer` / `WebRtcHangup`.
   Outbound RTCDataChannel at 10–20 Hz: latest 7-seg digits, agenda
   id + current step, last HID action from the transition ledger,
   `RoomObserver.status()`. Gateway `POST /api/webrtc/offer` only
   forwards SDP. Observe page gets a Connect control that renders
   that JSON beside the meters that already exist. Proof is an
   aiortc loopback test with no device.
2. **Keep the ear on PCM-over-WS.** `micCapture.ts` disables AEC,
   noise suppression, and AGC because those filters eat drums.
   Opus-in-WebRTC is the speech path AgentRTC wants. Moving the room
   mic onto it needs a measured onset-time comparison against the
   current worklet, and it should stay opt-in.
3. **Camera is the first real media track.** The iPad rear camera in
   the 2026-08-04 sensor role is the observation WebRTC is for.
   Inbound video on the same peer, written next to
   `build/observe/latest.wav`, keyed by `session_id`. Host ICE on the
   LAN. TLS is already Caddy `:8392`. TURN waits until a client is
   off-LAN; the airgap has no STUN to call.
4. **Commands stay gRPC.** `Hid`, `Transport`, and `Fs*` are the
   control plane. The data channel may carry the advisory
   control-focus lease from the 2026-08-04 note. It does not carry
   button bytes.
5. **A video track of the 7-seg only if a measured loop needs it.**
   `StreamScreen` already fans 7-seg out. OLED full-frame is a proto
   enum the servicer does not yield. Painting pixels is the AgentRTC
   compositor; synth's state is already structured.

That sequence makes a C2 take one artifact: HID in, display and
agenda and BPM out, optional picture of the panel, one session id
on the ledger. The command API does not have to wait on media.
