# Hearing Damage — engine-composed, meter-changing, kit-real

Session capstone (2026-08-09). The synth engine now composes, performs,
and (partway) operates the Deluge.

## Capabilities proven live tonight
- **Patterns as data**: `PatternData` proto; grooves are JSON, engine
  clock-leads them onto the device. `grooves/` + `grooves/gen/`.
- **The ear**: browser mic → WSS → engine `Observe` service; rolling
  30s window, RMS/onset/tempo analysis. Confirmed 116±2 BPM from the
  air repeatedly. `src/synth/engine/observe.py`, `ui/.../ObservePage`.
- **Acoustic agenda probes**: voices verified by the room, not just
  wire echo. `_probe_channel_voice`.
- **Firmware: HID input injection** (branch `rch/smsysex-diag`, submodule
  commit): sysex cases 3/4/5 inject buttons/pads/encoders via
  `uartInsertFakeChar` + encoder `restore()`. Engine has HANDS.
- **Engine-side 7-seg decode**: the machine reads its own display and
  recovered preset names unaided (pad = "S7 VAPOR PAD Z", kit = "KIT01").
  `src/synth/engine/sevenseg.py`. Engine has EYES.
- **smsysex fs**: session/ping/open/read work; latency-spiky, seq-matched
  with retries. `fs cat` pulls partial song XML. Parked as daylight work.

## The composition
`grooves/hearing-damage-full-meter.json` (+ generator): 5:05, 146 bars,
116 BPM, Bb minor. **Meter map** (our arrangement — the record is ~4/4;
these departures are ours): 6/4 intro · 4/4 verses/choruses w/ 2/4 catch
· 7/8 interlude · 5/4 bridge · 4/4 outro. Broken beat modeled on mic
window 05 (competing 133/105 pulses around 118). Played through KIT01 as
real drums — "a proper kit composition" (RH).

## Next: persist as a Deluge-native song
Path chosen (sneakernet, avoids flaky fs-write + multi-channel):
1. SAVE current song on device → SONG*.XML embeds the three chosen
   instruments (kit/bass/pad) + clip structure.
2. Upload/scp that XML to the engine (build/reference/).
3. Engine injects our notes into the clips' noteRows (hex format known:
   pos8·len8·vel2·... per note_row.cpp) and writes the file back.
4. scp to /SONGS/, load, play → persistent, portable, layered.

## Instrument manifest
`build/reference/instrument-manifest.json` — engine-read voice names.
