#!/usr/bin/env python3
"""Generate grooves/hearing-damage-evolving.json — a 16-bar evolving
approximation of the Hearing Damage (Thom Yorke) drum programming.

Composition-as-code: the phrase architecture lives here as logic;
the JSON artifact is its deterministic render (no randomness — same
file every run, diffable, revisable by editing the plan below).

Phrase plan (bars 0-15, 96 ticks/bar, 24 PPQN):
  0-1   intro: kick skeleton + backbeat, quarter hats
  2-3   eighth hats enter, pickup kick at phrase turn
  4-7   full 16th hat bed (velocity wave), bounce kick, bar-end pickups
  8-9   displacement episode: kicks regroup in 7/8-sized cells (84-tick
        accents) while hats hold straight 16ths — layered meter tension;
        snare answers the displaced cells, not the backbeat
  10-13 recovery + build: ghost-snare chatter, open-hat lifts
  14    peak bar with 32nd snare drag into the turn
  15    strip + snare build-fill, open hat hands the loop back to bar 0

Render: uv run python grooves/gen/hearing_damage_evolving.py
"""
import json
from pathlib import Path

BAR = 96          # 4/4 at 24 PPQN
BARS = 16
KICK, SNARE, HAT, OPEN = 36, 38, 42, 46

events: list[dict] = []


def hit(bar: int, tick: int, note: int, vel: int, dur: int = 4) -> None:
    events.append({"tick": bar * BAR + tick, "note": note, "vel": vel, "dur": dur})


for bar in range(BARS):
    intro = bar < 2
    displaced = bar in (8, 9)
    strip = bar == 15
    build = 10 <= bar <= 14

    # --- kicks -------------------------------------------------------
    if displaced:
        # 7/8-sized cells across the 2-bar episode: accent every 84 ticks
        if bar == 8:
            for t in (0, 84):
                hit(bar, t, KICK, 110, 8)
        else:
            hit(bar, 168 - BAR, KICK, 110, 8)   # cell landing mid-bar 9
            hit(bar, 60, KICK, 96, 8)           # re-approach the grid
    elif strip:
        hit(bar, 0, KICK, 112, 8)
    else:
        hit(bar, 0, KICK, 112, 8)
        hit(bar, 60, KICK, 98, 8)               # the pushed &-of-3 bounce
        if bar >= 4 and bar % 2 == 1:
            hit(bar, 90, KICK, 84, 6)           # bar-end pickup
        if build and bar >= 12:
            hit(bar, 78, KICK, 76, 6)           # extra a-of-4 syncopation

    # --- snares ------------------------------------------------------
    if displaced:
        # answer the 84-tick cells instead of the backbeat
        for t in (42, 126 - BAR) if bar == 9 else (42,):
            if 0 <= t < BAR:
                hit(bar, t, SNARE, 92, 5)
    elif strip:
        for i, t in enumerate((48, 60, 72, 78, 84, 90)):
            hit(bar, t, SNARE, 58 + i * 8, 4)   # rising build-fill
    else:
        hit(bar, 24, SNARE, 90, 5)
        hit(bar, 72, SNARE, 94 if bar % 4 == 3 else 90, 5)
        if build:
            for t in (66, 90):                   # ghost chatter
                hit(bar, t, SNARE, 46, 3)
        if bar == 14:                            # 32nd drag into the turn
            for i, t in enumerate((84, 87, 90, 93)):
                hit(bar, t, SNARE, 62 + i * 10, 3)

    # --- hats --------------------------------------------------------
    if intro:
        grid, base = 24, 60                      # quarters
    elif bar < 4:
        grid, base = 12, 58                      # eighths
    else:
        grid, base = 6, 44                       # full 16th bed
    if not strip:
        for t in range(0, BAR, grid):
            beat_pos = t % 24
            vel = base + (22 if beat_pos == 0 else 12 if beat_pos == 12 else 0)
            hit(bar, t, HAT, vel, 3)
    # open-hat lifts at phrase turns
    if bar in (3, 7, 11, 13):
        hit(bar, 90, OPEN, 72, 12)
    if strip:
        hit(bar, 90, OPEN, 76, 12)

groove = {
    "name": "hearing-damage-evolving",
    "bpm": 116,
    "bar_ticks": BAR * BARS,
    "notes": "16-bar evolving phrase, rendered by grooves/gen/"
             "hearing_damage_evolving.py — edit the plan there, not this file.",
    "events": sorted(events, key=lambda e: (e["tick"], e["note"])),
}

out = Path(__file__).parent.parent / "hearing-damage-evolving.json"
out.write_text(json.dumps(groove, indent=1) + "\n")
print(f"{out.name}: {len(events)} events, {BARS} bars @ {groove['bpm']} BPM")
