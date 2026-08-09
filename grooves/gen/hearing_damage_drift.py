#!/usr/bin/env python3
"""Hearing Damage (Thom Yorke) rendered for the Boards of Deluge pad.

The census (2026-08-08) says the loaded song routes everything to one
legato pad — so this arrangement carries the song's OTHER half: the
Bb-minor harmonic loop and bass throb, with the drive expressed as
dotted-pulse re-attacks (the pad articulates 116×1.5 shimmer) instead
of staccato drums. The beat vocabulary proper lives in
hearing-damage-approx.json, waiting for the Tempest.

Tunable iteration knobs are grouped at the top — the mic-analysis loop
(scratchpad listen.py) decides how they move between versions.

Render: uv run python grooves/gen/hearing_damage_drift.py
"""
import json
from pathlib import Path

BPM = 116
BAR = 96
BARS = 8                      # short loop = fast audition iterations

# ── iteration knobs ─────────────────────────────────────────────────
SWELL_GATE = 60               # chord tone gate (ticks) — release does the rest
SWELL_STAGGER = 12            # arpeggiated entry spacing between chord tones
BASS_PULSE_EVERY = 12         # eighth-note throb
BASS_GATE = 4                 # v2: shorter — more attack transient per pulse
SHIMMER_EVERY = 18            # dotted-eighth re-attacks (116 × 1.5 layer)
SHIMMER_OFFSET = 6            # v2: off the bass grid so the throb owns the pulse
SHIMMER_VEL = 38              # v2: ducked — it was filling the gaps
MELODY_VEL = 94
# ────────────────────────────────────────────────────────────────────

# Bb aeolian pitch classes (MIDI), voiced where the census says the pad
# speaks: bass 46-58, harmony 58-70, melody 70+.
Bb2, Db3, Gb2, Ab2 = 46, 49, 42, 44
# Verse loop, 2 bars per chord: i → VI → III → VII
PROG = [
    ("Bbm", 46, (58, 61, 65)),   # Bb  Db  F
    ("Gb",  42, (54, 58, 61)),   # Gb  Bb  Db
    ("Db",  49, (56, 61, 65)),   # Db  F   Ab... voiced Ab-Db-F
    ("Ab",  44, (56, 60, 63)),   # Ab  C   Eb
]

# Verse vocal hook, approximated: descending Db–C–Bb answers, sparse.
MELODY = [  # (bar, tick, note, dur)
    (1, 48, 73, 30),   # Db5
    (2, 0, 72, 24),    # C5
    (2, 48, 70, 40),   # Bb4
    (5, 48, 75, 24),   # Eb5 lift
    (6, 0, 73, 30),    # Db5
    (6, 60, 70, 60),   # Bb4 long resolve
]

events: list[dict] = []


def ev(bar: int, tick: int, note: int, vel: int, dur: int) -> None:
    events.append({"tick": bar * BAR + tick, "note": note, "vel": vel, "dur": dur})


for seg, (name, bass, chord) in enumerate(PROG):
    b0 = seg * 2  # two bars per chord
    # chord swell: staggered entries, re-swelled softer at bar 2
    for i, note in enumerate(chord):
        ev(b0, i * SWELL_STAGGER, note, 76 - i * 6, SWELL_GATE)
        ev(b0 + 1, i * SWELL_STAGGER, note, 66 - i * 4, SWELL_GATE)
    # bass throb: eighth pulses on the root, accent pattern 2-bar arc
    # (v2: deeper accent contrast so the pulse articulates on a pad)
    for bar_off in range(2):
        for k, t in enumerate(range(0, BAR, BASS_PULSE_EVERY)):
            accent = 26 if k % 4 == 0 else (12 if k % 2 == 0 else 0)
            ev(b0 + bar_off, t, bass, 58 + accent - bar_off * 4, BASS_GATE)
    # shimmer: dotted-pulse re-attacks on the chord's fifth, octave up
    fifth = chord[2] + 12
    for t in range(SHIMMER_OFFSET, BAR * 2, SHIMMER_EVERY):
        ev(b0 + t // BAR, t % BAR, fifth, SHIMMER_VEL, 5)

for bar, tick, note, dur in MELODY:
    ev(bar, tick, note, MELODY_VEL, dur)

groove = {
    "name": "hearing-damage-drift",
    "bpm": BPM,
    "bar_ticks": BAR * BARS,
    "notes": "Bb-minor harmonic skeleton of Hearing Damage voiced for the "
             "Boards of Deluge pad — rendered by grooves/gen/"
             "hearing_damage_drift.py; edit knobs there, not here.",
    "events": sorted(events, key=lambda e: (e["tick"], e["note"])),
}

out = Path(__file__).parent.parent / "hearing-damage-drift.json"
out.write_text(json.dumps(groove, indent=1) + "\n")
print(f"{out.name}: {len(events)} events, {BARS} bars @ {BPM} BPM")


# ── 24-bar arc variant: verse (8) → lift w/ hemiola (8) → release (8) ──
# The lift borrows the record's pre-chorus rise: brightened voicings and
# re-attacks grouped in THREES over the 4/4 grid (meter shift by feel,
# fixed track length — no grid change needed).
def render_arc() -> None:
    arc_events: list[dict] = []

    def aev(bar: int, tick: int, note: int, vel: int, dur: int) -> None:
        t = bar * BAR + tick
        if t < BAR * 24:
            arc_events.append({"tick": t, "note": note, "vel": vel, "dur": dur})

    # verse: reuse the 8-bar loop as-is
    for e in events:
        arc_events.append(dict(e))

    LIFT = [("Ab", 44, (56, 60, 63)), ("Db", 49, (56, 61, 65)),
            ("Gb", 42, (54, 58, 61, 66)), ("Ab", 44, (56, 60, 63, 68))]
    for seg, (name, bass, chord) in enumerate(LIFT):
        b0 = 8 + seg * 2
        for i, note in enumerate(chord):
            aev(b0, i * SWELL_STAGGER, note, 82 - i * 5, SWELL_GATE)
            aev(b0 + 1, i * SWELL_STAGGER, note, 72 - i * 4, SWELL_GATE)
        # hemiola: root re-attacks every 36 ticks — threes over fours
        for t in range(0, BAR * 2, 36):
            aev(b0 + t // BAR, t % BAR, bass, 74, 8)
        # rising line over the lift
        aev(b0, 60, chord[-1] + 12, 88, 42)
    # release: verse loop again, everything pulled back
    for e in events:
        arc_events.append({"tick": e["tick"] + BAR * 16, "note": e["note"],
                           "vel": max(30, e["vel"] - 16), "dur": e["dur"]})

    arc = {
        "name": "hearing-damage-arc",
        "bpm": BPM,
        "bar_ticks": BAR * 24,
        "notes": "24-bar arc: verse -> lift (hemiola, brightened) -> "
                 "release. Rendered by render_arc().",
        "events": sorted(arc_events, key=lambda e: (e["tick"], e["note"])),
    }
    out = Path(__file__).parent.parent / "hearing-damage-arc.json"
    out.write_text(json.dumps(arc, indent=1) + "\n")
    print(f"{out.name}: {len(arc_events)} events, 24 bars @ {BPM} BPM")


render_arc()
