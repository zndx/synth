#!/usr/bin/env python3
"""Hearing Damage — the definitive score. 116 BPM, ~5:05 arc.

The canonical arrangement, refined from a full night against the room:
 - structure proportioned to the record's verified 5:05
 - the KIT voice made BROKEN, not straight — the real track's beat votes
   competing pulses (133/105 around the 118 anchor, mic window 05), so
   kicks displace off the grid and snares answer the displacement
 - three voices on channels 0/1/2 (kit/bass/pad); via MIDI Follow only
   the ACTIVE clip sounds, so playing this with the kit clip active gives
   drums, the bass clip gives the throb, etc. Full layered mix needs the
   three clips on distinct MIDI input channels (device menu).

Durable score: this file IS the composition. The Deluge song XML (on
SAVE) is the performance capture; build/reference/instrument-manifest
names the voices. Render: uv run python grooves/gen/hearing_damage.py
"""
import json
from pathlib import Path

BPM = 116
BAR = 96
CH_KIT, CH_BASS, CH_PAD = 0, 1, 2
K_KICK, K_SNARE, K_HAT, K_OPEN = 36, 38, 42, 46

VERSE = [("Bbm", 46, (58, 61, 65)), ("Gb", 42, (54, 58, 61)),
         ("Db", 49, (56, 61, 65)), ("Ab", 44, (56, 60, 63))]
LIFT = [("Ab", 44, (56, 60, 63)), ("Db", 49, (56, 61, 65)),
        ("Gb", 42, (54, 58, 61, 66)), ("Ab", 44, (56, 60, 63, 68))]
SWAY = [("Bbm", 46, (58, 61, 65, 70)), ("Gb", 42, (54, 58, 61, 66))]

SECTIONS = [
    ("intro", 16, "intro"), ("verse1", 24, "verse"), ("chorus1", 16, "lift"),
    ("interlude", 8, "thin"), ("verse2", 16, "verse+"), ("chorus2", 16, "lift+"),
    ("bridge", 16, "sway"), ("outro", 35, "decay"),
]
TOTAL = sum(b for _, b, _ in SECTIONS)
events: list[dict] = []


def ev(bar, tick, note, vel, dur, ch):
    t = bar * BAR + tick
    if 0 <= t < TOTAL * BAR and 1 <= vel <= 127:
        events.append({"tick": t, "note": note, "vel": max(1, int(vel)), "dur": dur, "ch": ch})


def broken_beat(b0, bars, level, half=False):
    """The Yorke feel: kick on 1 and a PUSHED, displaced second kick that
    wanders (60/54/66 across bars, not a fixed &-of-3), snares answering
    the displacement, 16th hats with the accent wave."""
    disp = [60, 66, 54, 60]  # the wandering second-kick tick, per bar mod 4
    for two in range(0, bars, 2):
        for off in range(2):
            b = b0 + two + off
            if half:
                ev(b, 0, K_KICK, 112 * level, 8, CH_KIT)
                ev(b, 48, K_SNARE, 96 * level, 5, CH_KIT)
                for t in range(0, BAR, 24):
                    ev(b, t, K_HAT, 56 * level, 3, CH_KIT)
                continue
            ev(b, 0, K_KICK, 114 * level, 8, CH_KIT)
            d = disp[b % 4]
            ev(b, d, K_KICK, 96 * level, 8, CH_KIT)          # displaced kick
            if off == 1:
                ev(b, 90, K_KICK, 82 * level, 6, CH_KIT)     # bar-end pickup
            ev(b, 24, K_SNARE, 92 * level, 5, CH_KIT)        # backbeat
            ev(b, 72, K_SNARE, 92 * level, 5, CH_KIT)
            ev(b, d + 12, K_SNARE, 54 * level, 3, CH_KIT)    # ghost off the displaced kick
            step = 6 if level >= 0.85 else 12
            for t in range(0, BAR, step):
                bp = t % 24
                hv = 44 + (22 if bp == 0 else 12 if bp == 12 else 0)
                ev(b, t, K_HAT, hv * level, 3, CH_KIT)
            if off == 1:
                ev(b, 90, K_OPEN, 68 * level, 12, CH_KIT)


def bass(b0, bars, prog, level):
    for off in range(0, bars, 2):
        _, root, _ = prog[(off // 2) % len(prog)]
        for bo in range(2):
            for k, t in enumerate(range(0, BAR, 12)):
                acc = 22 if k % 4 == 0 else (10 if k % 2 == 0 else 0)
                ev(b0 + off + bo, t, root - 12, (66 + acc) * level, 7, CH_BASS)
            ev(b0 + off + bo, 42, root, 58 * level, 5, CH_BASS)


def pad(b0, bars, prog, level, hemiola=False):
    for off in range(0, bars, 2):
        _, root, chord = prog[(off // 2) % len(prog)]
        b = b0 + off
        for i, note in enumerate(chord):
            ev(b, i * 12, note, (76 - i * 4) * level, 60, CH_PAD)
        fifth = (chord[2] if len(chord) > 2 else chord[-1]) + 12
        for t in range(6, BAR * 2, 18):
            ev(b + t // BAR, t % BAR, fifth, 38 * level, 5, CH_PAD)
        if hemiola:
            for t in range(0, BAR * 2, 36):
                ev(b + t // BAR, t % BAR, root + 12, 70 * level, 8, CH_PAD)


bar = 0
for name, bars, tex in SECTIONS:
    if tex == "intro":
        broken_beat(bar + 8, bars - 8, 0.6)
        bass(bar, bars, VERSE, 0.55)
        pad(bar + 4, bars - 4, VERSE, 0.6)
    elif tex.startswith("verse"):
        lvl = 1.0 if tex.endswith("+") else 0.9
        broken_beat(bar, bars, lvl); bass(bar, bars, VERSE, lvl); pad(bar, bars, VERSE, 0.85)
    elif tex.startswith("lift"):
        broken_beat(bar, bars, 1.0); bass(bar, bars, LIFT, 1.0); pad(bar, bars, LIFT, 1.0, hemiola=True)
    elif tex == "thin":
        broken_beat(bar, bars, 0.5); bass(bar, bars, VERSE, 0.6)
    elif tex == "sway":
        broken_beat(bar, bars, 0.75, half=True); bass(bar, bars, SWAY, 0.7); pad(bar, bars, SWAY, 0.9)
    elif tex == "decay":
        broken_beat(bar, min(12, bars), 0.5, half=True); bass(bar, min(20, bars), VERSE, 0.5)
        pad(bar, bars, VERSE, 0.55); ev(bar + bars - 8, 0, 58, 40, 90, CH_PAD)
    bar += bars

score = {"name": "hearing-damage", "bpm": BPM, "bar_ticks": TOTAL * BAR,
         "notes": f"Definitive score, {TOTAL} bars = "
                  f"{TOTAL*240//BPM//60}:{TOTAL*240//BPM%60:02d} @ {BPM}. Broken beat "
                  "per mic window 05. Voices: kit ch0 / bass ch1 / pad ch2 (Follow: "
                  "active clip sounds). Rendered by grooves/gen/hearing_damage.py.",
         "events": sorted(events, key=lambda e: (e["tick"], e["ch"], e["note"]))}
out = Path(__file__).parent.parent / "hearing-damage.json"
out.write_text(json.dumps(score, indent=1) + "\n")
by_ch = {c: sum(1 for e in events if e["ch"] == c) for c in (0, 1, 2)}
print(f"hearing-damage.json: {len(events)} events "
      f"(kit {by_ch[0]}, bass {by_ch[1]}, pad {by_ch[2]}), "
      f"{TOTAL} bars = {TOTAL*240//BPM//60}:{TOTAL*240//BPM%60:02d}")
