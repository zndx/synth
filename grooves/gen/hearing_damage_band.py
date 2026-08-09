#!/usr/bin/env python3
"""Hearing Damage, three voices — the full 147-bar canvas for the
kit/bass/pad clip setup (MIDI channels 1/2/3 on-device = ch 0/1/2 here).

Built strictly on the PROVEN layer: channel-addressed realtime MIDI from
the clock leader. Section table shared with hearing_damage_full.py; the
pad keeps that arrangement's role, the kit gets the beat vocabulary from
hearing-damage-approx, the bass gets the record's throbbing root line.

Kit rows assume the Deluge convention (bottom row = 36 ascending); the
acoustic census (scratchpad channel_census.py) verifies before first
play and this file's KIT map is the one place to correct.

Render: uv run python grooves/gen/hearing_damage_band.py
"""
import json
from pathlib import Path

BPM = 116
BAR = 96
CH_KIT, CH_BASS, CH_PAD = 0, 1, 2

KIT = {"kick": 36, "snare": 38, "hat": 42, "open": 46}  # census-correctable

VERSE = [("Bbm", 46, (58, 61, 65)), ("Gb", 42, (54, 58, 61)),
         ("Db", 49, (56, 61, 65)), ("Ab", 44, (56, 60, 63))]
LIFT = [("Ab", 44, (56, 60, 63)), ("Db", 49, (56, 61, 65)),
        ("Gb", 42, (54, 58, 61, 66)), ("Ab", 44, (56, 60, 63, 68))]
SWAY = [("Bbm", 46, (58, 61, 65, 70)), ("Gb", 42, (54, 58, 61, 66))]
HOOK = [(48, 73, 30), (96, 72, 24), (144, 70, 40)]

SECTIONS = [
    ("intro", 16, "intro"), ("verse1", 24, "verse"), ("chorus1", 16, "lift"),
    ("interlude", 8, "thin"), ("verse2", 16, "verse+"), ("chorus2", 16, "lift+"),
    ("bridge", 16, "sway"), ("outro", 35, "decay"),
]
TOTAL = sum(b for _, b, _ in SECTIONS)

events: list[dict] = []


def ev(bar: int, tick: int, note: int, vel: int, dur: int, ch: int) -> None:
    t = bar * BAR + tick
    if t < TOTAL * BAR and 1 <= vel <= 127:
        events.append({"tick": t, "note": note, "vel": vel, "dur": dur, "ch": ch})


# ── kit: the 2-bar Hearing Damage loop, intensity-scaled ─────────────
def beat(b0: int, bars: int, level: float, half_time: bool = False) -> None:
    for two in range(0, bars, 2):
        for bar_off in range(2):
            b = b0 + two + bar_off
            v = lambda x: max(1, int(x * level))
            if half_time:
                ev(b, 0, KIT["kick"], v(112), 8, CH_KIT)
                ev(b, 48, KIT["snare"], v(96), 5, CH_KIT)
                for t in range(0, BAR, 24):
                    ev(b, t, KIT["hat"], v(56), 3, CH_KIT)
                continue
            ev(b, 0, KIT["kick"], v(112), 8, CH_KIT)
            ev(b, 60, KIT["kick"], v(98), 8, CH_KIT)
            if bar_off == 1:
                ev(b, 90, KIT["kick"], v(84), 6, CH_KIT)
            ev(b, 24, KIT["snare"], v(90), 5, CH_KIT)
            ev(b, 72, KIT["snare"], v(92), 5, CH_KIT)
            if level >= 0.8:
                for t in range(0, BAR, 6):
                    beat_pos = t % 24
                    hv = 44 + (22 if beat_pos == 0 else 12 if beat_pos == 12 else 0)
                    ev(b, t, KIT["hat"], v(hv), 3, CH_KIT)
            else:
                for t in range(0, BAR, 12):
                    ev(b, t, KIT["hat"], v(52 + (12 if t % 24 == 0 else 0)), 3, CH_KIT)
            if bar_off == 1:
                ev(b, 90, KIT["open"], v(68), 12, CH_KIT)


# ── bass: the record's insistent eighth-note root throb ──────────────
def bassline(b0: int, bars: int, prog: list, level: float) -> None:
    for offset in range(0, bars, 2):
        _, root, _ = prog[(offset // 2) % len(prog)]
        for bar_off in range(2):
            for k, t in enumerate(range(0, BAR, 12)):
                accent = 22 if k % 4 == 0 else (10 if k % 2 == 0 else 0)
                ev(b0 + offset + bar_off, t, root - 12,
                   max(1, int((66 + accent) * level)), 7, CH_BASS)
            # the little octave push into beat 3
            ev(b0 + offset + bar_off, 42, root, max(1, int(58 * level)), 5, CH_BASS)


# ── pad: swells + shimmer + hook (the proven drift material) ─────────
def pad(b0: int, bars: int, prog: list, level: float, hook: bool = False,
        hemiola: bool = False) -> None:
    for offset in range(0, bars, 2):
        _, root, chord = prog[(offset // 2) % len(prog)]
        b = b0 + offset
        for i, note in enumerate(chord):
            ev(b, i * 12, note, max(1, int((76 - i * 4) * level)), 60, CH_PAD)
        fifth = (chord[2] if len(chord) > 2 else chord[-1]) + 12
        for t in range(6, BAR * 2, 18):
            ev(b + t // BAR, t % BAR, fifth, max(1, int(38 * level)), 5, CH_PAD)
        if hemiola:
            for t in range(0, BAR * 2, 36):
                ev(b + t // BAR, t % BAR, root + 12, max(1, int(70 * level)), 8, CH_PAD)
    if hook:
        for rel, note, dur in HOOK:
            ev(b0 + rel // BAR, rel % BAR, note, int(84 * level), dur, CH_PAD)
        for rel, note, dur in HOOK:
            t = rel + BAR * 8
            if t < bars * BAR:
                ev(b0 + t // BAR, t % BAR, note, int(78 * level), dur, CH_PAD)


bar = 0
for name, bars, texture in SECTIONS:
    if texture == "intro":
        beat(bar + 8, bars - 8, 0.6)
        bassline(bar, bars, VERSE, 0.55)
        pad(bar + 4, bars - 4, VERSE, 0.6)
    elif texture.startswith("verse"):
        lvl = 1.0 if texture.endswith("+") else 0.9
        beat(bar, bars, lvl)
        bassline(bar, bars, VERSE, lvl)
        pad(bar, bars, VERSE, 0.85)
    elif texture.startswith("lift"):
        lvl = 1.0
        beat(bar, bars, lvl)
        bassline(bar, bars, LIFT, lvl)
        pad(bar, bars, LIFT, 1.0, hemiola=True)
    elif texture == "thin":
        beat(bar, bars, 0.5)
        bassline(bar, bars, VERSE, 0.6)
    elif texture == "sway":
        beat(bar, bars, 0.75, half_time=True)
        bassline(bar, bars, SWAY, 0.7)
        pad(bar, bars, SWAY, 0.9, hook=True)
    elif texture == "decay":
        beat(bar, min(12, bars), 0.5, half_time=True)
        bassline(bar, min(20, bars), VERSE, 0.5)
        pad(bar, bars, VERSE, 0.55)
        ev(bar + bars - 8, 0, 58, 40, 90, CH_PAD)  # the last held Bb
    bar += bars

groove = {
    "name": "hearing-damage-band",
    "bpm": BPM,
    "bar_ticks": TOTAL * BAR,
    "notes": "Three-voice full-length canvas (kit ch0 / bass ch1 / pad "
             "ch2). Rendered by grooves/gen/hearing_damage_band.py.",
    "events": sorted(events, key=lambda e: (e["tick"], e["ch"], e["note"])),
}

out = Path(__file__).parent.parent / "hearing-damage-band.json"
out.write_text(json.dumps(groove, indent=1) + "\n")
secs = TOTAL * 240 / BPM
print(f"{out.name}: {len(events)} events, {TOTAL} bars = "
      f"{int(secs // 60)}:{int(secs % 60):02d}, 3 channels")
