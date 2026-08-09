# DeviceModel: the consolidated Deluge FSM (design of record)

Proposed RH 2026-08-09 ("consolidate understandings into a comprehensive
FSM… filesystem purposefully surveyed and retained… a lightweight probe
to surface filesystem drift, like a lamport clock").

## Three layers, engine-side
1. **UI state** — view, menu position (lift navInfer engine-side onto
   sevenseg.py), modal states (prompts consume buttons — the blinking-NEW
   case). HID sequences consult the FSM before pressing.
2. **Performance state** — transport/clock leadership, active song,
   last-known save path.
3. **Filesystem model** — card tree retained in postgres
   (`card_files`, `surveys` via dbmate), served instantly ("as of survey
   N"); a POLITE SURVEYOR walks the card only when ack-latency says idle.
   Files page reads the model, never the card on demand.

## Drift probe (firmware, next flash)
- `fsclock`: uint32 write-counter (choke points: close-after-write,
  unlink, rename, mkdir) + card generation (FAT volume serial).
  One op: {"fsclock":{}} → {"^fsclock":{"gen":G,"c":N}}.
  Clock match ⇒ retained model provably current (Lamport ordering).
- **Ring journal**: last 16 (c, path) writes, queryable ⇒ drift is
  LOCATED, deltas re-surveyed without walks. Subsumes ^saved (buggy
  push → reliable pull).
- Same flash as the ack-priority fix (its 4th customer: serialization,
  save-notify, Files page, surveyor).

## No-firmware layer (start today)
FAT date/time from dir replies as a coarse mtime heuristic; postgres
index + surveyor + Files-page flip.

## Rhyme
This is converge/census discipline applied to hardware: observed vs
retained state with evidence and explicit freshness — the StudioRig
model made operational.

## Correction (RH review): no naïve Iceberg
Two failure modes fixed: (1) LAYOUT is the device's contract (songs
resolve samples by path) — must round-trip, not just persist as rows →
bin/materialize.py (survey+prefix → byte-faithful tree). (2) Content is
TYPED — understanding lives in parsed structure, above all the
REFERENCE GRAPH → bin/parse_corpus.py feeding card.songs +
card.sample_refs (case-folded FAT-truth resolution; XMLs cite
"SAMPLES/x.wav" without leading slash).

Layers: L0 CAS bytes (rustfs) · L1 layout manifests + materializer ·
L2 typed corpus tables · L3 DeviceModel. Iceberg serves L1/L2 only.

First-run findings (survey 2026-08-03-2031): 179 songs (fw 3.0.2–3.1.4),
2341 sample refs (2333 resolved, 8 dangling = integrity finding),
1165 samples with 877 ORPHANED (the unindexed treasury).

## Scratch vs Current (RH doctrine, 2026-08-09)
- **current** = best belief about what IS on the device: snapshots
  (were on the card at some point) + direct transfer observations.
  The atlas/Iceberg/CAS serve THIS. Listings are belief, verified
  best-effort; freshness reports the gap.
- **scratch** = intent in flight: files we (human or engine) mean for
  the device but which may not be [fully] transferred — transfers can
  fail. The injector's outputs stage here until a transfer OBSERVATION
  promotes them into current.
- Belief-update policy (bug fixed same day): smsysex dir can return
  empty/partial pages under load without erroring — implausible shrink
  (empty vs populated atlas, or < half) never overwrites belief; the
  read is distrusted and retried later.

## DST alignment (RH: "that aligns with our DST paradigm from Atelier")
The belief-update policy is informal Dempster-Shafer; formalize with the
CONSTELLATION-STANDARD library (signals/src/sigint/belief.py, ported to
atelier/src/atelier/classify/belief.py — FocalElement, BeliefAssignment,
combine_multiple(dempster|yager), DiscountConfig):
- per-path frame Θ = {as-atlas, changed, absent}
- mass constructors per evidence source: snapshot (age-decaying), dir
  read (reliability conditioned on load regime — today's implausible-
  shrink rule IS discounting), transfer observation (near-categorical),
  fsclock match (GLOBAL evidence: unchanged-since-survey over the whole
  tree in one message)
- freshness enum stays as the legible projection of [Bel, Pl]
Reuse, don't rewrite: port belief.py the way atelier did from signals —
and flag upstream that it has earned promotion to a shared component
(three consumers now).

## The temporal triad (complete — RH 2026-08-09)
- **scratch**  — intent in flight (meant for the device; may not land)
- **current**  — best belief about what IS on the device now
- **archive**  — what we once KNEW to be true, superseded by evidence
  (snapshot or direct observation) of change/removal. Not deletion:
  lifecycle facts — first_seen, last_seen, superseding evidence, content
  history — all materializable from the CAS. DST: the retained history
  of belief as mass moves to {changed}/{absent}. Pruning policy lives
  here: manifests forever; blobs prunable only when past retention AND
  evidenced-removed.
Aegir's Scratch→Current→Archive staging, applied to device epistemology.

## Gesture / Sequence / Objective (terminology of record — for Aegir SDG)
- **gesture**   — atomic input: button/pad press or release, encoder
  detent. What HID injection emits; what a human finger does.
- **sequence**  — ordered gestures with pacing and GUARDS: display
  evidence checked between steps, bail-out path required. Executed by
  the engine's hands, verified by its eyes, belief updated throughout.
- **objective** — a goal state expressed as verifiable evidence (agenda
  discipline): e.g. "card-quiet" (fs op < 1s), "song X loaded" (display
  shows its name). Sequences exist to move belief toward objectives.
First sequence executed 2026-08-09: load-song-by-browse — mechanically
sound (70 guarded steps, clean bail), strategically naive (linear hunt
through 180+ mixed-name entries). Lesson: sequences need bounded
feedback control or DIRECT ADDRESSING — the loadSong JSON op is the
firmware feature that converts this sequence from O(n) blind walk to
one addressed step.
