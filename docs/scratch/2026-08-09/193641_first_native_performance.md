# First native performance — SONG1010 plays in the room

**2026-08-09.** The vertical slice closed tonight: an engine-composed
groove (hearing-damage-full-meter, 116 BPM, B♭ minor, meter changes
intact) became a native Deluge song file, crossed to the SD card,
survived sha256 verification, loaded through the browser, and played
its 1,812 drum notes live in the room. RH: "IT'S PLAYING - drums are
live in the room!!"

## The pipeline that played

groove JSON → `bin/compose_song.py` (donor SONG1000 + noteDataWithSplitProb
injection, 28 hex/note) → `build/scratch/SONG1010.XML` (165,121 B,
sha a9c9c324…) → sneakernet ferry (agenda-modeled, probe-staged) →
sha read-back over the streaming pump (2.0 s) → browser walk to slot
1010 → hold-load launch → play.

## What broke and what it taught

- **Firmware dispatch starvation (ours):** the `sdRoutineLock` guard we
  added to `handleNextSysEx` starved every smsysex JSON op whenever the
  SD layer busy-waited. Fixed in oss-deluge `bcd7cb8c` — the lock now
  gates only `pumpStream()`. Diagnosed via our own ^stage frames
  (absent = dispatch never reached) against always-instant 7-seg sysex.
- **Seq-0 wildcard (engine):** `_reply_body` accepted seq 0 for every
  op, so any pushed JSON satisfied any pending RPC — the "card quiet in
  0.00s" lie. Seq 0 now valid only for session grants; probes refuse
  <10ms round-trips and drain stragglers.
- **Legacy note format (injector):** `noteDataWithLift` is parsed only
  for songs declaring firmware < c1.3.0 (`note_row.cpp:3504`). A 1.3.0
  donor renders it invisible — loaded clip, empty piano roll. Current
  format: `noteDataWithSplitProb`, pos8·len8·vel2·lift2·prob2·iter4·fill2.
- **Card-quiet is unreachable on this device:** the default preset is
  the sample-backed Boards of Deluge — even a NEW blank song holds
  samples. Procedure parked until the streaming-write firmware.
- **Armed ≠ launched:** hold-to-launch needs a final LOAD press
  (load+back flashing). Now step 4 of the load procedure — learned from
  RH's field report, resolved 3 premature claims FALSE.

## The paradigm that landed (ratified)

Procedure → Step → Item (MoP / FedWiki / Aegir ≤512-token items), with
the DisplayWatcher advancing steps from 7-seg evidence and probes
advancing stages where no display signature exists (the ferry). Every
probe verdict is a ledgered forecast (`calibration.py`): measurements
and causal theories are separate rows; theories surface WITH their live
state-aware Brier (`theory sample-song-loaded p=0.70 [Brier 0.30/n=2]`);
human confirms resolve gold, downstream successes silver (sha verify →
ferry claims); epoch = firmware × engine rev; negative verdicts at
depth get salted until the observer earns its record. End of session:
16 observer×state rows, the overclaimers wearing 0.25–0.37, the honest
observers 0.00–0.05.

## Next

- Bass + pad voices into SONG1010 (the groove already carries them —
  2,066 unmapped events waiting on multi-voice injection).
- Firmware build 3: streaming WRITE pump, fsclock, ping returns git sha
  (gives the ledger's epoch axis real teeth).
- Record the room performance; close hear-the-song with acoustic
  evidence next time (mic → 116 BPM verification).
- Sneakernet procedure generalizes: any scratch artifact can ride the
  agenda to the card.

## Addendum — the accident, properly attributed

The 4x-grid version (SONG1010, preserved on card) evoked Kid606 —
specifically *"Dead Serious About Hardcore-Live"* (RH's correction; not
"Hardcore Will Never Die" as first cited). The grid conflation:
groove ticks are 96/bar (24/quarter, the engine's live clock grid) but
song files are 96/quarter — injecting raw ticks played the piece 4x
compressed over a correct 116 clock (wire-measured 115.6 BPM).
Diagnosed by fusion: wire clock + kick-gap forensics + human ears.
SONG1011 = the true grid (ticks x4, kicks at dotted-half = 288).

## Coda — the perceptual loop closes on earned trust

~14:15 MDT (20:1x UTC), SONG1011 (true grid): hear-the-song went SATISFIED on FUSED
MACHINE EVIDENCE — no human attestation. wire (KIT016/1011 in display
tail) × audio (117.9 BPM lock on the composed 116) × ledger-earned α
(audio climbed 0.59→0.69 by testifying accurately through 12 timely
gold labels) → Bel(performing)=0.52 > 0.5. No threshold was moved.
The fusion penalized its senses for hedging during a mic outage
(availability IS trustworthiness), then let them rebuild by testimony.
The engine now believes — on calibrated, fused, scored evidence —
that its own composition is performing in the room.
