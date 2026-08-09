#!/usr/bin/env python3
"""Full-length Hearing Damage canvas — 147 bars @ 116 ≈ 5:05.

Section-table-driven: proportions from the record's published length
(5:05) with the section map approximated by ear; each section names a
texture built from the layers proven tonight (drift v3 verse, arc lift
hemiola). One pad renders everything today; when the SD card unjams and
the three-instrument song lands, the SAME table drives kit/bass/pad.

Render: uv run python grooves/gen/hearing_damage_full.py
"""
import json
from pathlib import Path

BPM = 116
BAR = 96

VERSE = [("Bbm", 46, (58, 61, 65)), ("Gb", 42, (54, 58, 61)),
         ("Db", 49, (56, 61, 65)), ("Ab", 44, (56, 60, 63))]
LIFT = [("Ab", 44, (56, 60, 63)), ("Db", 49, (56, 61, 65)),
        ("Gb", 42, (54, 58, 61, 66)), ("Ab", 44, (56, 60, 63, 68))]
SWAY = [("Bbm", 46, (58, 61, 65, 70)), ("Gb", 42, (54, 58, 61, 66))]
HOOK = [(48, 73, 30), (96, 72, 24), (144, 70, 40)]  # relative ticks

# (name, bars, texture)
SECTIONS = [
    ("intro", 16, "intro"),
    ("verse1", 24, "verse"),
    ("chorus1", 16, "lift"),
    ("interlude", 8, "thin"),
    ("verse2", 16, "verse+"),
    ("chorus2", 16, "lift+"),
    ("bridge", 16, "sway"),
    ("outro", 35, "decay"),
]

events: list[dict] = []
TOTAL = sum(bars for _, bars, _ in SECTIONS)


def ev(bar: int, tick: int, note: int, vel: int, dur: int) -> None:
    t = bar * BAR + tick
    if t < TOTAL * BAR and 1 <= vel <= 127:
        events.append({"tick": t, "note": note, "vel": vel, "dur": dur})


def bass_throb(b0: int, bars: int, root: int, base: int, gate: int = 4) -> None:
    for bar_off in range(bars):
        for k, t in enumerate(range(0, BAR, 12)):
            accent = 26 if k % 4 == 0 else (12 if k % 2 == 0 else 0)
            ev(b0 + bar_off, t, root, base + accent - (bar_off % 2) * 4, gate)


def swells(b0: int, chord: tuple, vel: int, re_swell: bool = True) -> None:
    for i, note in enumerate(chord):
        ev(b0, i * 12, note, vel - i * 4, 60)
        if re_swell:
            ev(b0 + 1, i * 12, note, vel - 10 - i * 3, 60)


def shimmer(b0: int, bars: int, fifth: int, vel: int) -> None:
    for t in range(6, BAR * bars, 18):
        ev(b0 + t // BAR, t % BAR, fifth, vel, 5)


def hemiola(b0: int, bars: int, root: int, vel: int) -> None:
    for t in range(0, BAR * bars, 36):
        ev(b0 + t // BAR, t % BAR, root, vel, 8)


bar = 0
for name, bars, texture in SECTIONS:
    prog = LIFT if "lift" in texture else (SWAY if texture == "sway" else VERSE)
    seg_bars = 2
    for offset in range(0, bars, seg_bars):
        seg = (offset // seg_bars) % len(prog)
        cname, root, chord = prog[seg]
        b0 = bar + offset
        fifth = chord[2] + 12 if len(chord) > 2 else chord[-1] + 12

        if texture == "intro":
            # Census: low rows are faint on this pad — voice the intro
            # throb an octave up so the opening is audible, and let the
            # chords in at bar 4 rather than 8.
            ramp = offset / max(1, bars - 2)
            bass_throb(b0, seg_bars, root + 12, 52 + int(20 * ramp))
            if offset >= 4:
                swells(b0, chord, 60 + int(14 * ramp))
        elif texture.startswith("verse"):
            plus = 6 if texture.endswith("+") else 0
            bass_throb(b0, seg_bars, root, 58 + plus)
            swells(b0, chord, 76 + plus)
            shimmer(b0, seg_bars, fifth, 38 + plus)
        elif texture.startswith("lift"):
            plus = 6 if texture.endswith("+") else 0
            swells(b0, chord, 82 + plus)
            hemiola(b0, seg_bars, root, 74 + plus)
            ev(b0, 60, chord[-1] + 12, 88 + plus, 42)
            if texture.endswith("+"):
                ev(b0 + 1, 24, chord[-1] + 24, 70, 36)
        elif texture == "thin":
            bass_throb(b0, seg_bars, root, 46)
            shimmer(b0, seg_bars, fifth, 44)
        elif texture == "sway":
            swells(b0, chord, 72)
            bass_throb(b0, seg_bars, root, 50, gate=6)
            for rel, note, dur in HOOK:
                t = offset * BAR + rel
                if t < bars * BAR:
                    ev(bar + t // BAR, t % BAR, note, 80, dur)
        elif texture == "decay":
            fade = 1.0 - offset / max(1, bars)
            v = int(30 + 40 * fade)
            bass_throb(b0, seg_bars, root, v - 8) if offset < bars - 10 else None
            if offset % 4 == 0:
                swells(b0, chord, v, re_swell=False)
            if offset >= bars - 8:
                ev(b0, 0, 58, max(24, v - 6), 90)  # the last held Bb
    bar += bars

groove = {
    "name": "hearing-damage-full",
    "bpm": BPM,
    "bar_ticks": TOTAL * BAR,
    "notes": f"Full-length canvas, {TOTAL} bars @ {BPM} = "
             f"{TOTAL * 240 // BPM // 60}:{TOTAL * 240 // BPM % 60:02d}. "
             "Section map by ear from the 5:05 record; rendered by "
             "grooves/gen/hearing_damage_full.py.",
    "events": sorted(events, key=lambda e: (e["tick"], e["note"])),
}

out = Path(__file__).parent.parent / "hearing-damage-full.json"
out.write_text(json.dumps(groove, indent=1) + "\n")
secs = TOTAL * 240 / BPM
print(f"{out.name}: {len(events)} events, {TOTAL} bars = {int(secs//60)}:{int(secs%60):02d} @ {BPM} BPM")
