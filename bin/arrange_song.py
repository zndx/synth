#!/usr/bin/env python3
"""Graft synth clips into a kit song — the arrangement assembler.

compose_song.py injects the kit; this adds pitched voices. Device-native
multi-clip songs (e.g. card 1106.XML) do NOT embed full <sound>/<kit>
bodies inside each clip — they set instrumentPresetName and put the
patch only in the song-level <instruments> block. claimOutput then
resolves the name (instrument_clip.cpp:3880). Embedding a full <sound>
from a single-synth template (SONG1001) worked for one clip and produced
Corr on multi-clip arrangements (SONG1013–1017).

Per voice we:
  1. clone a synth clip skeleton (attrs + arpeggiator + empty rows)
  2. strip any nested <sound>/<kit> so the clip is reference-only
  3. write noteRows (y = MIDI note, noteDataWithSplitProb, 28 hex/note)
  4. graft a matching <sound presetName=...> into <instruments>

Usage:
  uv run python bin/arrange_song.py build/scratch/SONG1013.XML \\
      grooves/hearing-damage-breathing.json \\
      --template build/reference/from-card/SONGS/SONG1001.XML \\
      --voice "1:bass:build/reference/from-card/SYNTHS/58-Equinoxe.XML" \\
      --voice "2:pad:"
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

GRID = 4  # groove 24 ticks/quarter → song file 96


def note_hex(events: list[dict]) -> str:
    out = []
    for e in sorted(events, key=lambda x: x["tick"]):
        vel = max(1, min(127, e.get("vel", 96)))
        prob = int(round(max(0.05, min(1.0, e.get("prob", 1.0))) * 20))
        iterance = max(0, min(0xFFFF, e.get("iter", 0)))
        fill = max(0, min(0xFF, e.get("fill", 0)))
        out.append(
            f"{e['tick'] * GRID:08X}{max(1, e.get('dur', 6)) * GRID:08X}"
            f"{vel:02X}{64:02X}{prob:02X}{iterance:04X}{fill:02X}"
        )
    return "0x" + "".join(out)


def clip_length_ticks(groove: dict, events: list[dict] | None = None) -> int:
    """Song-file ticks (96/quarter). Covers bar_ticks AND every note end."""
    bar = int(groove.get("bar_ticks", 96))
    pool = events if events is not None else groove.get("events", [])
    max_end = 0
    for e in pool:
        max_end = max(max_end, e["tick"] + max(1, e.get("dur", 6)))
    # pad one 16th so the final note is strictly inside the loop
    return max(bar, max_end + 1) * GRID


def rows_for(events: list[dict]) -> str:
    by_note: dict[int, list[dict]] = {}
    for e in events:
        by_note.setdefault(e["note"], []).append(e)
    rows = []
    for note in sorted(by_note):
        # Native multi-clip form (1106.XML): self-closing noteRow, SplitProb only.
        rows.append(
            f'\t\t\t\t<noteRow\n'
            f'\t\t\t\t\ty="{note}"\n'
            f'\t\t\t\t\tnoteDataWithSplitProb="{note_hex(by_note[note])}" />'
        )
    return "<noteRows>\n" + "\n".join(rows) + "\n\t\t\t</noteRows>"


def build_clip(template: str, events: list[dict], length: int,
               preset_name: str | None) -> str:
    """Reference-only synth clip: no nested instrument body."""
    clip = template
    # Drop full instrument bodies — modern songs resolve via <instruments>.
    clip = re.sub(r"<sound\b.*?</sound>\s*", "", clip, count=1, flags=re.S)
    clip = re.sub(r"<kit\b.*?</kit>\s*", "", clip, count=1, flags=re.S)
    clip = re.sub(r'length="\d+"', f'length="{length}"', clip, count=1)
    clip = re.sub(r"<noteRows>.*</noteRows>", rows_for(events),
                  clip, count=1, flags=re.S)
    if preset_name is not None:
        clip = re.sub(r'instrumentPresetName="[^"]*"',
                      f'instrumentPresetName="{preset_name}"', clip, count=1)
        if re.search(r'instrumentPresetFolder="', clip):
            clip = re.sub(r'instrumentPresetFolder="[^"]*"',
                          'instrumentPresetFolder="SYNTHS"', clip, count=1)
        else:
            clip = re.sub(r'(instrumentPresetName="[^"]*")',
                          r'\1\ninstrumentPresetFolder="SYNTHS"',
                          clip, count=1)
    # Strip kit-only attrs that single-synth templates sometimes carry.
    clip = re.sub(r'\naffectEntire="\d+"', "", clip)
    return clip


def _extract_sound_entry(song_xml: str, preset_name: str) -> str:
    m = re.search(
        r'<sound\s+presetName="' + re.escape(preset_name) + r'".*?</sound>',
        song_xml, re.S)
    if not m:
        raise SystemExit(f"template song lacks instruments entry for {preset_name}")
    return m.group(0)


def _sound_entry_from_preset(preset_xml: str, preset_name: str) -> str:
    """Preset FILE → instruments-block entry (strip file-header version attrs)."""
    m = re.search(r"<sound\b(.*?)>(.*)</sound>", preset_xml, re.S)
    if not m:
        raise SystemExit("preset file has no <sound> root")
    attrs, body = m.group(1), m.group(2)
    attrs = re.sub(
        r'\s*(firmwareVersion|earliestCompatibleFirmware)="[^"]*"', "", attrs)
    identity = (
        f'\n\t\t\tpresetName="{preset_name}"\n\t\t\tpresetFolder="SYNTHS"'
        '\n\t\t\tdefaultVelocity="64"\n\t\t\tisArmedForRecording="0"'
        '\n\t\t\tactiveModFunction="1"\n\t\t\tcolour="0"'
    )
    return f"<sound{identity}{attrs}>{body}</sound>"


def _check_references(text: str) -> None:
    s, e = text.find("<instruments>"), text.find("</instruments>")
    defined = set(re.findall(r'<(?:sound|kit)\s+presetName="([^"]*)"', text[s:e]))
    referenced = set(re.findall(r'instrumentPresetName="([^"]*)"', text))
    dangling = referenced - defined
    if dangling:
        raise SystemExit(
            f"DANGLING instrument references: {sorted(dangling)} "
            f"(defined: {sorted(defined)})")
    print(f"  reference check: {sorted(referenced)} all defined ✓")


def _check_no_nested_instruments(text: str) -> None:
    """Clips must not embed full sound/kit bodies (native multi-clip rule)."""
    for i, m in enumerate(re.finditer(r"<instrumentClip\b", text)):
        s = m.start()
        e = text.find("</instrumentClip>", s)
        body = text[s:e]
        # soundParams is fine; a full instrument root is not.
        if re.search(r"<sound\b", body) or re.search(r"<kit\b", body):
            raise SystemExit(
                f"clip[{i}] still embeds <sound>/<kit> — reference-only required")
    print("  nested-instrument check: clips are reference-only ✓")


def _check_notes_in_bounds(text: str) -> None:
    for i, m in enumerate(re.finditer(r"<instrumentClip\b", text)):
        s = m.start()
        e = text.find("</instrumentClip>", s)
        c = text[s:e]
        length = int(re.search(r'length="(\d+)"', c).group(1))
        over = 0
        for h in re.findall(r'noteDataWithSplitProb="0x([0-9A-Fa-f]+)"', c):
            if len(h) % 28 != 0:
                raise SystemExit(f"clip[{i}] note hex length {len(h)} not ÷28")
            for j in range(0, len(h), 28):
                pos = int(h[j:j + 8], 16)
                if pos >= length:
                    over += 1
        if over:
            raise SystemExit(
                f"clip[{i}] has {over} notes with pos >= length {length}")
    print("  bounds check: all note pos < clip length ✓")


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
    # Length covers the whole groove so kit + all voices share one loop.
    length = clip_length_ticks(groove)

    # Keep the kit clip length in sync (compose may have used bar_ticks only).
    text = re.sub(
        r'(<instrumentClip\b[^>]*?length=")\d+(")',
        rf"\g<1>{length}\g<2>", text, count=1, flags=re.S)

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
        if preset_path:
            preset_name = Path(preset_path).stem
        else:
            preset_name = re.search(
                r'instrumentPresetName="([^"]*)"', template).group(1)

        clip = build_clip(template, events, length, preset_name)
        end = text.find("</sessionClips>")
        head = text[:end].rstrip()
        text = head + "\n\t\t" + clip + "\n\t" + text[end:]

        if preset_xml is not None:
            entry = _sound_entry_from_preset(preset_xml, preset_name)
        else:
            entry = _extract_sound_entry(txml, preset_name)
        # Avoid duplicate instruments entries on re-run.
        if f'presetName="{preset_name}"' not in text[
                text.find("<instruments>"):text.find("</instruments>")]:
            iend = text.find("</instruments>")
            ihead = text[:iend].rstrip()
            text = ihead + "\n\t\t" + entry + "\n\t" + text[iend:]
        inserted.append((label, len(events), preset_name))

    _check_references(text)
    _check_no_nested_instruments(text)
    _check_notes_in_bounds(text)

    song_path.write_text(text)
    total_notes = sum(
        len(h) // 28 for h in
        re.findall(r'noteDataWithSplitProb="0x([0-9A-F]+)"', text))
    for label, n, patch in inserted:
        print(f"  + {label}: {n} events · patch: {patch}")
    print(f"{song_path.name}: {len(text)} bytes · length={length} · "
          f"{total_notes} notes decode back")


if __name__ == "__main__":
    main()
