# Deluge device model — SysML v2 design note

Status: DRAFT for review (RH). Companion artifacts:
`src/synth/ontology/` (projector skeleton), `020418_engine_proto_sketch.md`
(the proto realization), `020419_acp_harness_sessions.md`.

## Purpose

Represent the Deluge — the physical device, its memory structure, and its
protocol envelope — so that (a) synth's own engine, UI, and lineup share
one structure, and (b) ontology-aware federated engines (aegir) can
consume it **by reference** without any signals-protocol RPC changes.

Precedents: gaius RASE (SysML v2 semantic mapping + TraceableId digital
thread) for the modeling discipline; aegir's aperture/admission arc
(sector-extension) for how an external vocabulary joins the semantic
layer; the design-token provenance-header convention for derivation
discipline.

## Model organization

Two layers, deliberately separated:

- **Definitions** (`DelugeDefs`): any Deluge — parts, ports, interfaces,
  constraints, variability. Derived largely from the vendored firmware.
- **Individuals** (`DelugeIndividuals`): *this* device — serial identity,
  firmware version, SD contents, current song — as snapshots/timeslices.
  The tri-root temporal staging (scratch → current → archive) maps onto
  timeslice bands of the device individual, giving the lineup's left nav
  and the model the same temporal affordances.

## Interface inventory (the spine)

Three `interface def`s, one per control surface, each realized 1:1 by a
`Deluge` gRPC service RPC group (see proto sketch):

| Interface | Flows | Firmware source |
|---|---|---|
| `RealtimeMidi` | out: notes/CC/clock (cable 1), MPE (cable 2); in: CC feedback (MIDI Follow) | `src/deluge/io/midi/midi_follow.cpp`, `r_usb_pmidi_descriptor.c` |
| `SmSysexRpc` | request/response verbs `session open close dir read write delete mkdir rename copy move utime ping` (cable 3) | `src/deluge/storage/smsysex.cpp` |
| `ScreenStream` | out: OLED full/RLE-delta frames, 7-seg digests; in: re-arm requests | `src/deluge/hid/hid_sysex.cpp` |

Plus physical ports: audio out, CV/gate, downstream USB-MIDI host.

## Part structure (memory model)

`Song ▸ Clip ▸ Instrument (synth preset | kit | MIDI/CV track) ▸ Sample`
as part/reference composition. **This is the same graph the lineup
projects**: notes = part usages, wikilinks = reference usages, lenses =
`clips` / `instruments` / `memory`. One structure, two projections
(machine: SysML/OWL; human: kasten). Kumo-flow canvases are a third
projection — the connection-usage view (clip → instrument → output
routing) — which keeps novel control surfaces provably aligned with the
ontology.

## Constraint inventory (operational envelope)

Encoded as SysML `constraint` usages on the interfaces, each with a
firmware citation, so peers check feasibility against the model instead
of rediscovering it:

| Constraint | Value | Source |
|---|---|---|
| SysEx message cap (both directions) | 1024 bytes | `midi_device.h:160`, `midi_engine.h:117` |
| Concurrent smsysex file handles | 4 (LRU-evicted) | `smsysex.cpp` |
| smsysex sessions / msg ids | 15 / 1–7 | `smsysex.cpp:64-72` |
| Screen stream re-arm | ≤ 2 s | `hid_sysex.cpp` (`midiDisplayUntil`) |
| Screen frame throttle | needs ≥ 512 B free in send buffer | `hid_sysex.cpp` |
| smsysex queuing | stalls while device does its own SD I/O | `smsysex.cpp` (`currentlyAccessingCard`) |
| OLED geometry | 128×48 mono, 768 B/frame | `hid_sysex.cpp` |
| USB cables | 3 (cable 3 reserved for SysEx) | `r_usb_pmidi_descriptor.c`, `midi_engine.cpp:562-566` |

Violations by a federated caller answer with the existing Remediate
vocabulary: `UNSATISFIABLE` (envelope), `UNGROUNDED`/`COINED_LOCAL`
(unknown device terms) — no protocol extension needed.

## Variability

Display variant (OLED | 7-seg — swappable at runtime), community feature
flags (runtime feature settings), firmware version line. Modeled as
variation points on the definitions, selected on the individual.

## Provenance & the projector

Hard rule: **load-bearing facts are derived, not authored.** The
projector (`src/synth/ontology/`) extracts VID/PID, cable count, SysEx
command inventory, and the constraint table from the pinned
`components/oss-deluge` source and stamps every derived fragment:

```
Derived: oss-deluge@<sha> <path>
```

A submodule bump makes drift detectable (same mechanism as the design
tokens). Hand-authored model content (part structure semantics, naming)
lives separately from derived fragments so regeneration never clobbers
judgment.

## Federation: artifact-by-reference

- signals-protocol stays minimal. Synth's `Status` advertises a
  `deluge` capability; the model travels as a **content-addressed
  artifact**: SysML v2 textual source (authoring form) + OWL/SKOS
  projection (consumption form for aegir's aperture).
- Trust: ship the artifact with certificates — HermiT consistency for
  the OWL projection, kvasir proof DAGs for model↔firmware derivation
  claims — under the already-reserved `zndx.verify.v1` namespace.
- If a formal exchange channel is wanted later, propose `zndx.model.v1`
  additively upstream (mirroring how `zndx.verify.v1` was reserved).
  Not needed to start.

## Open questions

1. OWL projection shape: direct KerML/SysML-v2-metamodel mapping vs. a
   pragmatic SKOS+OWL fragment matching aegir's aperture expectations —
   lean pragmatic first, metamodel-faithful later.
2. Where composition *behavior* lives (SysML `action`/`state` for song
   playback, clip launch): defer until the engine's Deluge service grows
   composition ops.
3. Namespace: `synth.deluge:` vs constellation-level `deluge:` — decide
   at aperture-admission time with aegir.
