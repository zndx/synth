# Studio haplotype census — MBSE-subordinate admission (v2)

Status: DRAFT v2 for review (RH). **Supersedes the v1 sector-20
proposal** (ratified 2026-08-04: no new sector; slot below the
aperture). Coordination artifact: draft stacked PR on `zndx/sdg-corpora`
partitioning upstream needs vs haplotype-local content. All coining in
`sdg:` only; CCO/BFO/IOF are scaffolding — linked, never extended.
IRIs verified against CCO v2.1 (2026-04-04), BFO-2020 core, IOF Core
202602.

## The reframe: haplotype, not sector

A studio rig is not a knowledge domain (FIBO/FHIR/WITSML are); it is
**one configured system**. What it needs from SDG is the general
capacity to admit *descriptions of engineered systems* — which is
sector 18's existing remit (`18.1 MBSE`, `18.1.1 SYSML`, KerML
dependency already declared). aegir already names MBSE as the
system-model carrier for cross-domain composition
(`manufacturing_integration.ttl`); the studio rig is the first live
exercise of that intent, with real hardware keeping it honest.

**Haplotype** (term of art — needs a `skos:scopeNote` at birth per the
reserved-word discipline): the metamodel tier is the genotype (what a
broadly-specified system *can* be); `STUDIO` is a haplotype — a
particular coherent bundle of variant selections (7-seg display,
3-cable USB-MIDI, CV/gate fan-out, this ensemble) that travels
together and is instantiated by an actual rig. Maps onto SysML
variability (variation points on definitions, selections on
individuals), not onto taxonomy.

Sector code 20 stays free for a genuine content domain (e.g. music
theory, someday).

## SKOS tier (revised)

- **No new `sdg:TopicDomain`, no new aperture point.**
- `sdg:STUDIO` lands as a specialization node under the MBSE genus —
  exact notation slot (`18.1.x`) is **aegir's call** (it owns the
  notation tree); `skos:broader` ∧ `skos:narrower` at birth, dotted
  notation extending its parent by one segment, haplotype scope note.
- The aperture ask to aegir becomes: *harden 18.1 MBSE admission for
  system-model content; here is the first system.*

## Headline work item: the bounded SysML-v2/KerML → OWL profile

The general capacity MBSE needs — a **profile, not the full
metamodel** (full metamodel-faithful OWL mapping is where this dies:
definition/usage duality and feature typing don't map cleanly to OWL
DL). Scope of the slice:

- part / port / interface / connection **definitions and usages**
- individuals / snapshots / timeslices (temporal bands align with the
  scratch → current → archive roots)
- constraint usages (operational envelopes)
- variability (variation points + selections — the haplotype mechanism)

The existing gates are the instruments that keep the profile honest:
HermiT 0-unsat, triad entailment, notation consistency, OQuaRE ≥ 3.5,
discriminability ≥ 0.95. **Verification slice before committing the
census wholesale**: one device + one port class + one enum through
vocab-lowering, end-to-end, to prove content below the aperture still
reaches the relational projection.

## OWL tier — class skeletons (unchanged from v1 review)

These are the **OWL shadow the projector emits from the SysML source**
(SysML = authoring form, OWL = consumption form; artifact-by-reference,
admitted *through* the MBSE gate):

```turtle
sdg:StudioRig rdfs:subClassOf cco:ont00000995 ;              # Material Artifact
    skos:closeMatch <https://spec.industrialontologies.org/ontology/construct/EngineeredSystem> .

sdg:GrooveboxSampler            rdfs:subClassOf cco:ont00000132 .  # Recording Device
sdg:SynthstromDeluge            rdfs:subClassOf sdg:GrooveboxSampler .
sdg:AnalogDrumMachine           rdfs:subClassOf cco:ont00000995 .
sdg:SequentialTempest           rdfs:subClassOf sdg:AnalogDrumMachine .
sdg:HybridMonophonicSynthesizer rdfs:subClassOf cco:ont00000995 .
sdg:SequentialPro3              rdfs:subClassOf sdg:HybridMonophonicSynthesizer .
sdg:PolyphonicAnalogSynthesizer rdfs:subClassOf cco:ont00000995 .
sdg:MoogOne                     rdfs:subClassOf sdg:PolyphonicAnalogSynthesizer .
sdg:EurorackSystem              rdfs:subClassOf cco:ont00000995 .
# Eurorack modules NOT modeled individually; patch state = individuals/timeslices.

# Mereology bridge — general SDG improvement, upstream candidate
sdg:partOf   rdfs:subPropertyOf obo:BFO_0000176 .   # continuant part of
sdg:contains rdfs:subPropertyOf obo:BFO_0000178 .   # has continuant part

# Connector pattern (CCO's own: material part BEARING function; specs
# as Prescriptive ICE). Sites only for cavities; jacks are object
# parts, not fiat parts; cco "Port" ont00001258 is a seaport.
sdg:ConnectorComponent rdfs:subClassOf cco:ont00000995 .
sdg:MidiPort  rdfs:subClassOf sdg:ConnectorComponent ,
    [ owl:onProperty obo:BFO_0000196 ; owl:someValuesFrom sdg:MidiInterfaceFunction ] .
sdg:CvPort    rdfs:subClassOf sdg:ConnectorComponent ,
    [ owl:onProperty obo:BFO_0000196 ; owl:someValuesFrom sdg:CvInterfaceFunction ] .
sdg:GatePort  rdfs:subClassOf sdg:ConnectorComponent ,
    [ owl:onProperty obo:BFO_0000196 ; owl:someValuesFrom sdg:GateInterfaceFunction ] .
sdg:AudioPort rdfs:subClassOf sdg:ConnectorComponent ,
    [ owl:onProperty obo:BFO_0000196 ; owl:someValuesFrom sdg:AudioInterfaceFunction ] .
sdg:MidiInterfaceFunction  rdfs:subClassOf cco:ont00000323 .  # Artifact Function
sdg:CvInterfaceFunction    rdfs:subClassOf cco:ont00000323 .
sdg:GateInterfaceFunction  rdfs:subClassOf cco:ont00000323 .
sdg:AudioInterfaceFunction rdfs:subClassOf cco:ont00000323 .
sdg:MidiSpecification rdfs:subClassOf cco:ont00000965 .       # Prescriptive ICE
# vendor MIDI charts -> spec individuals + cco Artifact Model (ont00001045)

# Observer/client devices (multi-client web app)
sdg:TabletComputer rdfs:subClassOf cco:ont00000420 .  # Computer
sdg:LaptopComputer rdfs:subClassOf cco:ont00000420 .
sdg:Smartphone     rdfs:subClassOf cco:ont00000057 .  # Mobile Telephone
sdg:Microphone     rdfs:subClassOf cco:ont00000736 .  # Transducer
# camera genus: cco:ont00000199 exists — reuse directly
# monitoring streams: Descriptive ICE (cco:ont00000853)
```

Style rules: single clean genus (no redundant double-parents); `≡`
genus+differentia for OQuaRE; `iao:0000115` + label everywhere;
distinguishing features so kvasir doesn't fold tables.

## Census: firmware-derived Deluge facts (live-verified 2026-08-04)

| Fact | Value | Source / verification |
|---|---|---|
| USB VID:PID | 16d0:0ce2 | descriptor + lsusb, live |
| MIDI cables | 3 (cable 3 reserved SysEx) | descriptor; live post-flash |
| Firmware | community 1.3.0 (own build, `7922933`) | identity reply, live |
| Display variant (this unit) | 7-segment (4 digits) | HID 7-seg reply, live |
| SysEx cap | 1024 B each way | `midi_device.h:160` |
| smsysex verbs | session open close dir read write delete mkdir rename copy move utime ping | `smsysex.cpp` |
| smsysex limits | 4 handles · 15 sessions · queued behind SD I/O | `smsysex.cpp` |
| Screen re-arm | ≤ 2 s | `hid_sysex.cpp` |
| Interface split | MIDI = control/performance; SysEx = data/display; NO SysEx transport | firmware survey |
| Remote transport | Global MIDI Commands (note/CC/PC): PLAY RECORD LOOP … NEXT_SONG; 0xFA/0xFC + clock | `playback_handler.cpp` |
| Mic | internal = left ADC when unplugged; remote capture via pre-authored AudioClip + MIDI trigger; `IntMic` marker, 24-bit/44.1k | firmware survey |
| Speaker | main mix only, jack-gated; playback = WAV→SD via smsysex → kit row → MIDI note (root 36) | firmware survey |
| Hazards | speaker↔mic feedback (same jack state); mono→stereo flip on internal record; no USB audio; no remote RMS | firmware survey |

Provenance: model entry ONLY via the projector with
`Derived: oss-deluge@<sha> <path>` stamps (`src/synth/ontology/facts.py`).

## Partition: upstream vs staged vs haplotype-local

**(a) Upstream — aegir SoT, general infrastructure (the PR's ask):**
- Bounded SysML-v2/KerML → OWL admission profile at 18.1 MBSE
- `sdg:STUDIO` node under MBSE + haplotype scope note
- Mereology bridge (`sdg:partOf`/`sdg:contains` ⊑ BFO_0000176/178)
- Generic connector pattern (ConnectorComponent + interface functions +
  Prescriptive-ICE specs) — reusable by any hardware domain
- Observer/client device classes (Tablet/Laptop/Smartphone/Microphone)
- Defect fixes: malformed `bfo:00000995` ×15; http-vs-https `cco:` in 3
  files; stale corpora publish (banned `DirectiveICE` alias); strategy
  lens one re-seed behind SoT

**(b) Staged for admission — content offered through the MBSE gate,
published to corpora only after ratification:**
- Studio device domain classes + product models (the turtle above)
- Vendor MIDI implementation charts as spec/Artifact-Model individuals
- Enum collections (vocab-lowering candidates)

**(c) Haplotype-local — synth-side forever, travels
artifact-by-reference:**
- The SysML source (`src/synth/ontology/sysml/deluge.sysml` and
  successors) — the authoring form
- Firmware-derived facts + `Derived:` stamped fragments
- The rig's named individuals, snapshots/timeslices, patch states
- The census itself; certificates (HermiT + kvasir) shipped with the
  projected artifact under `zndx.verify.v1`
