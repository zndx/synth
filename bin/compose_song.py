#!/usr/bin/env python3
"""Compose a groove into a donor Deluge song — the injector.

Takes a donor song XML (the device's own serialization: instruments
embedded, empty noteRows) and a groove JSON (our score-as-data), and
emits a NEW song into build/scratch/ — the scratch namespace: intent
bound for the device, promoted to current only by transfer observation.

Injection facts (verified against c1.3.0 + fw4.0 serializations):
 - tick grids are IDENTICAL: quarter = 96 ticks both sides
 - tempo: timePerTimerTick = round(44100*60 / (BPM*96))
 - notes: noteDataWithLift attribute per noteRow — 22 hex chars/note:
   pos(8) len(8) vel(2) lift(2) prob(2); prob 0x14 = always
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


def note_hex(events: list[dict]) -> str:
    out = []
    for e in sorted(events, key=lambda x: x["tick"]):
        vel = max(1, min(127, e.get("vel", 96)))
        out.append(f"{e['tick']:08X}{max(1, e.get('dur', 6)):08X}"
                   f"{vel:02X}{64:02X}{0x14:02X}")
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

    # Clip length → the groove's loop length (kit clip is the only clip).
    text = re.sub(r'(<instrumentClip\b[^>]*?length=")\d+(")',
                  rf'\g<1>{bar_ticks}\g<2>', text, count=1, flags=re.S)

    # Group events by drumIndex.
    by_drum: dict[int, list[dict]] = {}
    skipped = 0
    for e in groove["events"]:
        if e.get("ch", 0) != 0:
            continue  # kit voice only in this donor
        idx = note_map.get(e["note"])
        if idx is None:
            skipped += 1
            continue
        by_drum.setdefault(idx, []).append(e)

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
        attr = f'noteDataWithLift="{note_hex(events)}"\n' + "\t" * 5
        text = text[:m.start(2)] + attr + text[m.start(2):]
        injected += len(events)

    out = Path("build/scratch") / f"{args.name}.XML"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text)

    # Validate: our own decoder must read back exactly what we wrote.
    back = sum(len(h) // 22 for h in
               re.findall(r'noteDataWithLift="0x([0-9A-F]+)"', out.read_text()))
    print(f"{out}: {out.stat().st_size} bytes · bpm {bpm} (tpt {tpt}) · "
          f"clip {bar_ticks} ticks")
    print(f"notes injected {injected} across {len(by_drum)} drums · "
          f"decode-back {back} · skipped {skipped}")
    assert back == injected, "decode-back mismatch"


if __name__ == "__main__":
    main()
