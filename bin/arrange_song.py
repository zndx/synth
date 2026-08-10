#!/usr/bin/env python3
"""Graft synth clips into a kit song — the arrangement assembler.

compose_song.py injects the kit; this adds pitched voices: for each
requested (channel -> clip) mapping it clones a device-written synth
clip TEMPLATE (structure + embedded <sound> patch), regenerates its
<noteRows> from the groove channel (y = MIDI note, 28-hex SplitProb
records, GRID-scaled), optionally swaps the embedded patch for another
preset file, and inserts the clip into the base song's <sessionClips>.
All clips share the template's section, so one launch fires the full
arrangement.

Usage:
  uv run python bin/arrange_song.py build/scratch/SONG1013.XML \
      grooves/hearing-damage-breathing.json \
      --template build/reference/from-card/SONGS/SONG1001.XML \
      --voice "1:bass:build/reference/from-card/SYNTHS/41-Sub or fm.XML" \
      --voice "2:pad:"
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

GRID = 4          # groove 24 ticks/quarter -> song file 96


def note_hex(events: list[dict]) -> str:
    out = []
    for e in sorted(events, key=lambda x: x["tick"]):
        vel = max(1, min(127, e.get("vel", 96)))
        prob = int(round(max(0.05, min(1.0, e.get("prob", 1.0))) * 20))
        iterance = max(0, min(0xFFFF, e.get("iter", 0)))
        fill = max(0, min(0xFF, e.get("fill", 0)))
        out.append(f"{e['tick'] * GRID:08X}{max(1, e.get('dur', 6)) * GRID:08X}"
                   f"{vel:02X}{64:02X}{prob:02X}{iterance:04X}{fill:02X}")
    return "0x" + "".join(out)


def rows_for(events: list[dict]) -> str:
    by_note: dict[int, list[dict]] = {}
    for e in events:
        by_note.setdefault(e["note"], []).append(e)
    rows = []
    for note in sorted(by_note):
        rows.append(f'\t\t\t\t<noteRow\n\t\t\t\t\ty="{note}"\n'
                    f'\t\t\t\t\tnoteDataWithSplitProb="{note_hex(by_note[note])}" />')
    # Matched span starts AT <noteRows>; the original's preceding
    # newline+indent survives, so add none here.
    return "<noteRows>\n" + "\n".join(rows) + "\n\t\t\t</noteRows>"


def build_clip(template: str, events: list[dict], length: int,
               preset_xml: str | None, preset_name: str | None) -> str:
    clip = template
    clip = re.sub(r'length="\d+"', f'length="{length}"', clip, count=1)
    clip = re.sub(r"<noteRows>.*</noteRows>", rows_for(events),
                  clip, count=1, flags=re.S)
    if preset_xml is not None and preset_name is not None:
        sound = re.search(r"<sound\b.*</sound>", preset_xml, re.S)
        if not sound:
            raise SystemExit("preset file has no <sound> block")
        clip = re.sub(r"<sound\b.*</sound>", lambda _: sound.group(0),
                      clip, count=1, flags=re.S)
        clip = re.sub(r'instrumentPresetName="[^"]*"',
                      f'instrumentPresetName="{preset_name}"', clip, count=1)
    return clip


def _extract_sound_entry(song_xml: str, preset_name: str) -> str:
    """Pull a <sound presetName="..."> instruments-block entry verbatim."""
    import re as _re
    m = _re.search(r'<sound\s+presetName="' + _re.escape(preset_name) + r'".*?</sound>',
                   song_xml, _re.S)
    if not m:
        raise SystemExit(f"template song lacks instruments entry for {preset_name}")
    return m.group(0)


def _sound_entry_from_preset(preset_xml: str, preset_name: str) -> str:
    """Shape a preset FILE's <sound> root into an instruments-block
    entry: identity attrs prepended, file-header attrs dropped."""
    import re as _re
    m = _re.search(r"<sound\b(.*?)>(.*)</sound>", preset_xml, _re.S)
    if not m:
        raise SystemExit("preset file has no <sound> root")
    attrs, body = m.group(1), m.group(2)
    attrs = _re.sub(r'\s*(firmwareVersion|earliestCompatibleFirmware)="[^"]*"', "", attrs)
    identity = (f'\n\t\t\tpresetName="{preset_name}"\n\t\t\tpresetFolder="SYNTHS"'
                '\n\t\t\tdefaultVelocity="64"\n\t\t\tisArmedForRecording="0"'
                '\n\t\t\tactiveModFunction="1"\n\t\t\tcolour="0"')
    return f"<sound{identity}{attrs}>{body}</sound>"


def _check_references(text: str) -> None:
    """The lesson of five ferries: every clip's instrument reference must
    resolve in <instruments> — a dangling name is FILE_CORRUPTED on
    device (instrument_clip.cpp:3886). Fail the build, not the load."""
    import re as _re
    s, e = text.find("<instruments>"), text.find("</instruments>")
    defined = set(_re.findall(r'<(?:sound|kit)\s+presetName="([^"]*)"', text[s:e]))
    referenced = set(_re.findall(r'instrumentPresetName="([^"]*)"', text))
    dangling = referenced - defined
    if dangling:
        raise SystemExit(f"DANGLING instrument references: {sorted(dangling)} "
                         f"(defined: {sorted(defined)})")
    print(f"  reference check: {sorted(referenced)} all defined ✓")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("song")
    ap.add_argument("groove")
    ap.add_argument("--template", required=True)
    ap.add_argument("--voice", action="append", required=True,
                    help="ch:label:preset-file (empty preset keeps template patch)")
    args = ap.parse_args()

    song_path = Path(args.song)
    text = song_path.read_text()
    groove = json.loads(Path(args.groove).read_text())
    length = groove.get("bar_ticks", 96) * GRID

    txml = Path(args.template).read_text()
    t0 = txml.find("<instrumentClip")
    t1 = txml.find("</instrumentClip>") + len("</instrumentClip>")
    template = txml[t0:t1]

    inserted = []
    for spec in args.voice:
        ch_s, label, preset_path = spec.split(":", 2)
        ch = int(ch_s)
        events = [e for e in groove["events"] if e.get("ch", 0) == ch]
        if not events:
            print(f"  ! ch{ch} ({label}): no events — skipped")
            continue
        preset_xml = Path(preset_path).read_text() if preset_path else None
        preset_name = Path(preset_path).stem if preset_path else None
        clip = build_clip(template, events, length, preset_xml, preset_name)
        end = text.find("</sessionClips>")
        # Device seam convention: clips separated by \n + two tabs, and
        # \n + one tab before the container close.
        head = text[:end].rstrip()
        text = head + "\n\t\t" + clip + "\n\t" + text[end:]

        # The clip is only a REFERENCE — define its instrument in the
        # song-level <instruments> block, or the device rules the file
        # corrupted at resolution time (instrument_clip.cpp:3886).
        if preset_xml is not None and preset_name is not None:
            entry = _sound_entry_from_preset(preset_xml, preset_name)
        else:
            tmpl_preset = re.search(r'instrumentPresetName="([^"]*)"', clip).group(1)
            entry = _extract_sound_entry(txml, tmpl_preset)
        iend = text.find("</instruments>")
        ihead = text[:iend].rstrip()
        text = ihead + "\n\t\t" + entry + "\n\t" + text[iend:]
        inserted.append((label, len(events),
                         preset_name or "template patch"))

    _check_references(text)
    song_path.write_text(text)
    total_rows = len(re.findall(r'noteDataWithSplitProb="0x([0-9A-F]+)"', text))
    total_notes = sum(len(h) // 28 for h in
                      re.findall(r'noteDataWithSplitProb="0x([0-9A-F]+)"', text))
    for label, n, patch in inserted:
        print(f"  + {label}: {n} events · patch: {patch}")
    print(f"{song_path.name}: {len(text)} bytes · {total_rows} noted rows · "
          f"{total_notes} notes decode back")


if __name__ == "__main__":
    main()
