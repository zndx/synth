#!/usr/bin/env python3
"""Compose a groove into a donor Deluge song — the injector.

Takes a donor song XML (the device's own serialization: instruments
embedded, empty noteRows) and a groove JSON (our score-as-data), and
emits a NEW song into build/scratch/ — the scratch namespace: intent
bound for the device, promoted to current only by transfer observation.

Injection facts (verified against c1.3.0 + fw4.0 serializations):
 - tick grids are IDENTICAL: quarter = 96 ticks both sides
 - tempo: timePerTimerTick = round(44100*60 / (BPM*96))
 - notes: noteDataWithSplitProb attribute per noteRow — 28 hex chars/note:
   pos(8) len(8) vel(2) lift(2) prob(2) iterance(4) fill(2);
   prob 0x14 = always, iterance 0 = every time, fill 0 = normal.
   (noteDataWithLift is LEGACY: the 1.3.0 parser only reads it when the
   song header declares firmware < c1.3.0 — injecting it into a 1.3.0
   donor yields a silent, note-free clip. note_row.cpp:3504)
 - kit rows address by drumIndex (position in kit)

Usage:
  uv run python bin/compose_song.py build/reference/SONG1000.XML \
      grooves/take-verse-kit.json SONG1010 --map 36:0,38:5,42:8,46:9
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


# Groove grid is 24 ticks/quarter (96/bar — the engine's live clock
# grid); song files are 96 ticks/quarter. Injecting raw ticks plays 4x
# compressed (the SONG1010 breakcore accident — wire clock measured
# 115.6 BPM while the room heard ~174-folded chaos and RH heard Kid606).
GRID = 4


def note_hex(events: list[dict]) -> str:
    """Generative fields ride per-event from the groove JSON:
      prob 0.0-1.0 -> firmware 1..20 (0x14 = always)
      iter         -> iterance encoding (0 = every pass)
      fill         -> fill-conditioned (0 = normal)
    A probabilistic spec makes each pass a fresh sample from the
    composition's envelope — the room realizes a distribution, and the
    fusion's audio expectations must widen to match."""
    out = []
    for e in sorted(events, key=lambda x: x["tick"]):
        vel = max(1, min(127, e.get("vel", 96)))
        prob = int(round(max(0.05, min(1.0, e.get("prob", 1.0))) * 20))
        iterance = max(0, min(0xFFFF, e.get("iter", 0)))
        fill = max(0, min(0xFF, e.get("fill", 0)))
        out.append(f"{e['tick'] * GRID:08X}{max(1, e.get('dur', 6)) * GRID:08X}"
                   f"{vel:02X}{64:02X}{prob:02X}{iterance:04X}{fill:02X}")
    return "0x" + "".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("donor")
    ap.add_argument("groove")
    ap.add_argument("name", help="output song name, e.g. SONG1010")
    ap.add_argument("--map", default="36:0,38:5,42:8,46:9",
                    help="groove note -> kit drumIndex")
    args = ap.parse_args()

    text = Path(args.donor).read_text()
    groove = json.loads(Path(args.groove).read_text())
    note_map = {int(k): int(v) for k, v in
                (pair.split(":") for pair in args.map.split(","))}

    bpm = groove.get("bpm", 120)
    bar_ticks = groove.get("bar_ticks", 96)
    tpt = round(44100 * 60 / (bpm * 96))
    text = re.sub(r'timePerTimerTick="\d+"',
                  f'timePerTimerTick="{tpt}"', text, count=1)

    # Group events by drumIndex.
    by_drum: dict[int, list[dict]] = {}
    skipped = 0
    max_end = 0
    for e in groove["events"]:
        if e.get("ch", 0) != 0:
            continue  # kit voice only in this donor
        max_end = max(max_end, e["tick"] + max(1, e.get("dur", 6)))
        idx = note_map.get(e["note"])
        if idx is None:
            skipped += 1
            continue
        by_drum.setdefault(idx, []).append(e)

    # Clip length must strictly contain every note pos (pos >= length is
    # invalid on device). bar_ticks alone under-ran the breathing groove
    # by 9 events (SONG1012/1013).
    clip_len = max(bar_ticks, max_end + 1) * GRID
    text = re.sub(r'(<instrumentClip\b[^>]*?length=")\d+(")',
                  rf'\g<1>{clip_len}\g<2>', text, count=1, flags=re.S)

    # Inject noteDataWithLift into each target row's opening tag. Rows
    # appear in drumIndex order inside the clip's <noteRows> block.
    clip_at = text.find("<sessionClips>")
    injected = 0
    for idx, events in sorted(by_drum.items()):
        pattern = re.compile(
            r'(<noteRow\n(?:\t+colourOffset="\d+"\n)?\t+)(drumIndex="'
            + str(idx) + r'">)')
        m = pattern.search(text, clip_at)
        if not m:
            print(f"  ! no noteRow for drumIndex {idx} — skipped "
                  f"{len(events)} events")
            continue
        attr = f'noteDataWithSplitProb="{note_hex(events)}"\n' + "\t" * 5
        text = text[:m.start(2)] + attr + text[m.start(2):]
        injected += len(events)

    out = Path("build/scratch") / f"{args.name}.XML"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)

    # Validate: our own decoder must read back exactly what we wrote.
    back = sum(len(h) // 28 for h in
               re.findall(r'noteDataWithSplitProb="0x([0-9A-F]+)"', out.read_text()))
    print(f"{out}: {out.stat().st_size} bytes · bpm {bpm} (tpt {tpt}) · "
          f"clip_len {clip_len} (bar_ticks {bar_ticks}, max_end {max_end})")
    print(f"notes injected {injected} across {len(by_drum)} drums · "
          f"decode-back {back} · skipped {skipped}")
    assert back == injected, "decode-back mismatch"
    # Bounds: every injected note pos must be < clip length.
    over = 0
    for h in re.findall(r'noteDataWithSplitProb="0x([0-9A-F]+)"', out.read_text()):
        for j in range(0, len(h), 28):
            if int(h[j:j + 8], 16) >= clip_len:
                over += 1
    assert over == 0, f"{over} notes with pos >= clip length {clip_len}"


if __name__ == "__main__":
    main()
