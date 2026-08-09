#!/usr/bin/env python3
"""night-swim — a piece FOR the Boards of Deluge pad, not against it.

Idiomatic drone writing: slow harmonic tide (4 bars per chord), wide
staggered voicings with long release tails, a root re-attack that
breathes like water rather than pulsing like a beat, and sparse
pentatonic glints high up. 32 bars at 72 BPM ≈ 1:47 per pass.

Arc: A (bars 0-15) intimate and low · B (16-27) opens upward and
brightens · coda (28-31) thins back to the floor, hands the loop over.

Render: uv run python grooves/gen/night_swim.py
"""
import json
from pathlib import Path

BPM = 72
BAR = 96
BARS = 32

# (name, bass, voicing, glint pool) — Bb minor waters, warm extensions.
# Voicings widen and rise through section B.
JOURNEY = [
    # ── A: intimate ──
    ("Bbm9",   46, (58, 61, 65, 72), (70, 73, 77)),
    ("Gbmaj7", 42, (54, 58, 61, 65), (66, 70, 73)),
    ("Dbmaj7", 49, (56, 60, 63, 68), (68, 72, 75)),
    ("Abadd9", 44, (56, 58, 63, 67), (67, 70, 75)),
    # ── B: opens upward ──
    ("Ebm9",   51, (58, 63, 66, 70, 77), (73, 75, 80)),
    ("Gbmaj9", 54, (61, 65, 68, 73, 80), (75, 78, 82)),
    ("Fm7",    53, (60, 63, 68, 72, 79), (72, 75, 80)),
    # ── coda: back to the floor ──
    ("Bbm(add11)", 46, (58, 63, 65), (70, 75)),
]

events: list[dict] = []


def ev(bar: int, tick: int, note: int, vel: int, dur: int) -> None:
    tick = bar * BAR + tick
    if tick < BAR * BARS:
        events.append({"tick": tick, "note": note, "vel": vel, "dur": dur})


for seg, (name, bass, chord, glints) in enumerate(JOURNEY):
    b0 = seg * 4
    in_b = 4 <= seg <= 6
    coda = seg == len(JOURNEY) - 1

    # staggered chord entries — slower stagger than beat-mode, tails long
    for i, note in enumerate(chord):
        ev(b0, i * 30, note, 62 - i * 4 + (8 if in_b else 0), 84)
    # bar-3 re-swell, softer, top tones only — the tide coming back in
    if not coda:
        for i, note in enumerate(chord[1:]):
            ev(b0 + 2, 24 + i * 30, note, 48 - i * 3 + (6 if in_b else 0), 72)

    # breathing root: one low re-attack per bar, velocity arcs over 4 bars
    for bar_off in range(4):
        vel = (52, 58, 56, 46)[bar_off] + (6 if in_b else 0)
        if coda and bar_off >= 2:
            continue  # let the floor go quiet before the loop turns
        ev(b0 + bar_off, 0, bass, vel, 60)
        # half-bar echo an octave up, barely there
        ev(b0 + bar_off, 48, bass + 12, vel - 18, 36)

    # glints: sparse high tones, one or two per 4-bar segment
    ev(b0 + 1, 60, glints[0], 58 + (8 if in_b else 0), 48)
    if len(glints) > 2 and not coda:
        ev(b0 + 3, 36, glints[2 if in_b else 1], 52, 60)

groove = {
    "name": "night-swim",
    "bpm": BPM,
    "bar_ticks": BAR * BARS,
    "notes": "Idiomatic drone piece for the Boards of Deluge pad — "
             "rendered by grooves/gen/night_swim.py.",
    "events": sorted(events, key=lambda e: (e["tick"], e["note"])),
}

out = Path(__file__).parent.parent / "night-swim.json"
out.write_text(json.dumps(groove, indent=1) + "\n")
print(f"{out.name}: {len(events)} events, {BARS} bars @ {BPM} BPM")
