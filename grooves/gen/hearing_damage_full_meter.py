#!/usr/bin/env python3
"""Hearing Damage — full-length arrangement WITH meter changes.

Honesty: the record is ~5:05, 116 BPM, Bb minor, and essentially 4/4.
The time-signature changes here are OUR arrangement's evolution (the
Radiohead language grafted on), not a transcription — 4/4 is home, and
the piece departs to 6/4 (intro), 7/8 (interlude), 5/4 (bridge), with a
2/4 catch bar folded into the choruses.

Engine mechanism: 24 PPQN grid, eighth = 12 ticks. A meter is just a bar
length (4/4=96, 7/8=84, 5/4=120, 6/4=144, 2/4=48). We build the whole
song as an explicit list of bars of varying length, then place kit/bass/
pad events per bar; the clock leader loops the total. Kit accents adapt
to each meter — that's the audible payload.

Render: uv run python grooves/gen/hearing_damage_full_meter.py
"""
import json
from pathlib import Path

BPM = 116
E = 12                                   # ticks per eighth
CH_KIT, CH_BASS, CH_PAD = 0, 1, 2
KICK, SNARE, HAT, OPEN = 36, 38, 42, 46

# Bb aeolian harmony; (root, chord voicing). Advances every 2 bars.
VERSE = [(46, (58, 61, 65)), (42, (54, 58, 61)), (49, (56, 61, 65)), (44, (56, 60, 63))]
LIFT = [(44, (56, 60, 63)), (49, (56, 61, 65)), (42, (54, 58, 61, 66)), (44, (56, 60, 63, 68))]
SWAY = [(46, (58, 61, 65, 70)), (42, (54, 58, 61, 66))]

# ── the bar list: (meter_ticks, section, texture) ───────────────────
def build_bars():
    bars = []
    def add(n, mt, section, tex):
        for _ in range(n):
            bars.append((mt, section, tex))
    add(8, 144, "intro", "wide")           # 6/4
    add(24, 96, "verse1", "drive")         # 4/4
    for _ in range(4):                     # chorus1: 4×(4/4,4/4,4/4,2/4)
        for mt in (96, 96, 96, 48):
            bars.append((mt, "chorus1", "lift" if mt == 96 else "catch"))
    add(12, 84, "interlude", "broken")     # 7/8
    add(16, 96, "verse2", "drivep")        # 4/4
    for _ in range(4):                     # chorus2
        for mt in (96, 96, 96, 48):
            bars.append((mt, "chorus2", "liftp" if mt == 96 else "catch"))
    add(12, 120, "bridge", "odd")          # 5/4
    add(42, 96, "outro", "decay")          # 4/4
    return bars


BARS = build_bars()
TOTAL = sum(mt for mt, _, _ in BARS)
events = []
# outro fade bookkeeping
_outro_bars = [i for i, (_, s, _) in enumerate(BARS) if s == "outro"]
_outro0, _outro_n = _outro_bars[0], len(_outro_bars)


def ev(t, note, vel, dur, ch):
    if 0 <= t < TOTAL and 1 <= int(vel) <= 127:
        events.append({"tick": int(t), "note": note, "vel": int(vel), "dur": dur, "ch": ch})


def kit(b0, mt, tex, bar_idx):
    """Meter-aware drums — the accents shift with the bar length."""
    if tex == "wide":  # 6/4 intro: sparse, enters late
        if bar_idx >= 4:
            ev(b0, KICK, 96, 8, CH_KIT)
            ev(b0 + 72, KICK, 84, 8, CH_KIT)
            ev(b0 + 120, OPEN, 60, 14, CH_KIT)
        return
    if tex == "broken":  # 7/8: groups 2+2+3, hats straight through 7
        for g in (0, 24, 48):
            ev(b0 + g, KICK, 108 if g == 0 else 92, 8, CH_KIT)
        ev(b0 + 48, SNARE, 96, 5, CH_KIT)          # snare on the 3-group
        ev(b0 + 60, SNARE, 52, 3, CH_KIT)          # ghost inside the 3
        for e in range(7):
            ev(b0 + e * E, HAT, 50 + (18 if e == 0 else 0), 3, CH_KIT)
        return
    if tex == "odd":  # 5/4: kick 1&4, snare 3, quarter hats — hypnotic
        ev(b0, KICK, 110, 8, CH_KIT)
        ev(b0 + 72, KICK, 94, 8, CH_KIT)
        ev(b0 + 48, SNARE, 92, 5, CH_KIT)
        ev(b0 + 96, SNARE, 50, 3, CH_KIT)          # ghost on beat 5
        for q in range(5):
            ev(b0 + q * 24, HAT, 48 + (16 if q == 0 else 0), 3, CH_KIT)
        return
    if tex == "catch":  # 2/4 turnaround
        ev(b0, KICK, 112, 8, CH_KIT)
        ev(b0 + 24, SNARE, 96, 5, CH_KIT)
        ev(b0 + 36, SNARE, 60, 3, CH_KIT)
        return
    # 4/4 family: drive / drivep / lift / liftp / decay — the broken beat
    lvl = {"drive": 0.9, "drivep": 1.0, "lift": 1.0, "liftp": 1.0, "decay": 1.0}[tex]
    if tex == "decay":
        pos = (bar_idx - _outro0) / max(1, _outro_n)
        lvl = max(0.2, 1.0 - pos)                  # fade over the outro
    disp = (60, 66, 54, 60)[bar_idx % 4]           # wandering second kick
    odd = bar_idx % 2 == 1
    ev(b0, KICK, 114 * lvl, 8, CH_KIT)
    ev(b0 + disp, KICK, 96 * lvl, 8, CH_KIT)
    ev(b0 + 24, SNARE, 92 * lvl, 5, CH_KIT)
    ev(b0 + 72, SNARE, 92 * lvl, 5, CH_KIT)
    ev(b0 + disp + 12, SNARE, 54 * lvl, 3, CH_KIT)  # ghost off the displaced kick
    step = 6 if lvl >= 0.7 else 12
    for t in range(0, 96, step):
        bp = t % 24
        ev(b0 + t, HAT, (44 + (22 if bp == 0 else 12 if bp == 12 else 0)) * lvl, 3, CH_KIT)
    if odd and lvl > 0.4:
        ev(b0 + 90, KICK, 82 * lvl, 6, CH_KIT)
        if tex in ("lift", "liftp"):
            ev(b0 + 90, OPEN, 70 * lvl, 12, CH_KIT)


def bass(b0, mt, root, level):
    """Eighth throb in 4/4-ish meters; quarter pulses in odd meters."""
    step = E if mt in (96, 48) else 24
    for k, t in enumerate(range(0, mt, step)):
        acc = 20 if (t % 48 == 0) else (8 if k % 2 == 0 else 0)
        ev(b0 + t, root - 12, (62 + acc) * level, 7, CH_BASS)


def pad(b0, mt, chord, level, hemiola=False):
    for i, note in enumerate(chord):
        ev(b0 + i * E, note, (74 - i * 4) * level, min(mt, 72), CH_PAD)
    fifth = (chord[2] if len(chord) > 2 else chord[-1]) + 12
    for t in range(6, mt, 18):
        ev(b0 + t, fifth, 36 * level, 5, CH_PAD)
    if hemiola:
        for t in range(0, mt, 36):
            ev(b0 + t, chord[0] + 12, 68 * level, 8, CH_PAD)


# ── emit ────────────────────────────────────────────────────────────
def prog_for(section):
    if section.startswith("chorus"):
        return LIFT
    if section == "bridge":
        return SWAY
    return VERSE


tick = 0
section_bar = {}   # section -> running bar index within section
timeline = []      # (section, meter, start_tick) for the printed map
prev_section = None
for mt, section, tex in BARS:
    idx = section_bar.get(section, 0)
    if section != prev_section:
        timeline.append((section, mt, tick))
        prev_section = section
    prog = prog_for(section)
    root, chord = prog[(idx // 2) % len(prog)]

    kit(tick, mt, tex, idx)
    if section == "intro":
        bass(tick, mt, root, 0.55)
        if idx >= 2:
            pad(tick, mt, chord, 0.6)
    elif section == "interlude":
        bass(tick, mt, root, 0.6)                    # 7/8: bass + hats, no pad
    elif tex == "decay":
        pos = (idx - _outro0) / max(1, _outro_n) if False else idx / 42
        lvl = max(0.25, 1.0 - idx / 46)
        bass(tick, mt, root, lvl * 0.8)
        if idx % 2 == 0:
            pad(tick, mt, chord, lvl * 0.7)
    else:
        lvl = 1.0 if tex.endswith("p") else 0.9
        bass(tick, mt, root, lvl)
        pad(tick, mt, chord, 0.9, hemiola=section.startswith("chorus"))

    section_bar[section] = idx + 1
    tick += mt

score = {
    "name": "hearing-damage-full-meter", "bpm": BPM, "bar_ticks": TOTAL,
    "notes": "Full-length arrangement with meter changes (6/4 intro · 4/4 "
             "verses/choruses w/ 2/4 catch · 7/8 interlude · 5/4 bridge · "
             "4/4 outro). Voices kit ch0 / bass ch1 / pad ch2; via Follow the "
             "ACTIVE clip sounds. grooves/gen/hearing_damage_full_meter.py.",
    "events": sorted(events, key=lambda e: (e["tick"], e["ch"], e["note"])),
}
out = Path(__file__).parent.parent / "hearing-damage-full-meter.json"
out.write_text(json.dumps(score, indent=1) + "\n")

tickdur = 60.0 / BPM / 24
secs = TOTAL * tickdur
print(f"hearing-damage-full-meter.json: {len(events)} events, "
      f"{len(BARS)} bars = {int(secs//60)}:{int(secs%60):02d}")
print("─ meter map ─")
names = {144: "6/4", 96: "4/4", 84: "7/8", 120: "5/4", 48: "2/4"}
for section, mt, t in timeline:
    s = t * tickdur
    print(f"  {int(s//60)}:{int(s%60):02d}  {section:10s} {names.get(mt, '?')}")
