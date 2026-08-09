#!/usr/bin/env python3
"""L2: promote typed card content into semantic Iceberg tables.

The corpus is TYPED — song/preset XMLs and samples — and the Deluge
understanding lives in their structure, above all the REFERENCE GRAPH
(song→sample, kit→sample). Device truths handled here that naïve joins
would botch: FAT paths are case-insensitive, and XMLs cite samples as
``SAMPLES/foo.wav`` (no leading slash, sometimes case-drifted).

Tables (one append per survey, same timeline as card.files):
  card.songs        path · firmware · tempo ticks · clips · sections
  card.sample_refs  source_path · ref_raw · sample_path (resolved | null)

Usage: uv run python bin/parse_corpus.py 2026-08-03-2031
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import s3fs
import zstandard

BUCKET = "synth-card"
sys.path.insert(0, str(Path(__file__).parent))
from ingest_snapshot import catalog  # configured pyiceberg SqlCatalog


def get_fs() -> s3fs.S3FileSystem:
    return s3fs.S3FileSystem(
        key=os.environ["RUSTFS_ACCESS_KEY"],
        secret=os.environ["RUSTFS_SECRET_KEY"],
        endpoint_url=f"http://{os.environ.get('RUSTFS_ADDRESS', '127.0.0.1:9000')}",
    )


def ensure_tables(cat):
    import pyarrow as pa
    songs_schema = pa.schema([
        ("survey_label", pa.string()), ("path", pa.string()),
        ("firmware", pa.string()), ("time_per_tick", pa.int64()),
        ("clips", pa.int64()), ("note_rows", pa.int64()),
        ("notes", pa.int64()), ("size", pa.int64()),
    ])
    refs_schema = pa.schema([
        ("survey_label", pa.string()), ("source_path", pa.string()),
        ("source_kind", pa.string()),          # song | kit | synth
        ("ref_raw", pa.string()),
        ("sample_path", pa.string()),          # resolved layout path or null
    ])
    tables = {}
    for name, schema in (("card.songs", songs_schema),
                         ("card.sample_refs", refs_schema)):
        try:
            tables[name] = (cat.load_table(name), schema)
        except Exception:
            tables[name] = (cat.create_table(name, schema=schema), schema)
    return tables


SAMPLE_REF = re.compile(r'fileName="([^"]+\.(?:wav|aif|aiff|WAV|AIF|AIFF))"', re.I)
NOTE_HEX = re.compile(r'noteData\w*="0x([0-9A-Fa-f]*)"')


def main(label: str) -> None:
    fs = get_fs()
    cat = catalog()
    files = cat.load_table("card.files").scan(
        row_filter=f"survey_label == '{label}'").to_arrow().to_pylist()

    # Case-folded layout index — the FAT-truth resolver.
    by_folded = {r["path"].lower(): r["path"] for r in files if not r["is_dir"]}
    dctx = zstandard.ZstdDecompressor()

    def blob(sha: str) -> str:
        with fs.open(f"{BUCKET}/cas/{sha[:2]}/{sha}.zst", "rb") as f:
            return dctx.decompress(f.read()).decode("ascii", "replace")

    song_rows, ref_rows = [], []
    kinds = {"/SONGS/": "song", "/KITS/": "kit", "/SYNTHS/": "synth"}
    for r in files:
        if r["is_dir"] or not r["sha256"]:
            continue
        kind = next((k for p, k in kinds.items() if r["path"].startswith(p)), None)
        if kind is None or not r["path"].upper().endswith(".XML"):
            continue
        text = blob(r["sha256"])
        if kind == "song":
            fw = re.search(r'firmwareVersion="([^"]+)"', text)
            tpt = re.search(r'timePerTimerTick="(\d+)"', text)
            hexes = NOTE_HEX.findall(text)
            song_rows.append({
                "survey_label": label, "path": r["path"],
                "firmware": fw.group(1) if fw else None,
                "time_per_tick": int(tpt.group(1)) if tpt else None,
                "clips": text.count("<instrumentClip"),
                "note_rows": text.count("<noteRow"),
                "notes": sum(len(h) // 22 for h in hexes),
                "size": r["size"],
            })
        for m in SAMPLE_REF.finditer(text):
            raw = m.group(1).replace("\\", "/")
            folded = ("/" + raw.lstrip("/")).lower()
            ref_rows.append({
                "survey_label": label, "source_path": r["path"],
                "source_kind": kind, "ref_raw": raw,
                "sample_path": by_folded.get(folded),
            })

    import pyarrow as pa
    tables = ensure_tables(cat)
    if song_rows:
        t, s = tables["card.songs"]
        t.append(pa.Table.from_pylist(song_rows, schema=s))
    if ref_rows:
        t, s = tables["card.sample_refs"]
        t.append(pa.Table.from_pylist(ref_rows, schema=s))

    resolved = sum(1 for r in ref_rows if r["sample_path"])
    referenced = {r["sample_path"] for r in ref_rows if r["sample_path"]}
    all_samples = {r["path"] for r in files
                   if not r["is_dir"] and r["path"].startswith("/SAMPLES/")
                   and r["path"].lower().endswith((".wav", ".aif", ".aiff"))}
    orphans = all_samples - referenced
    print(f"survey {label}: {len(song_rows)} songs parsed, "
          f"{len(ref_rows)} sample refs ({resolved} resolved, "
          f"{len(ref_rows) - resolved} dangling)")
    print(f"samples on card: {len(all_samples)} · referenced: {len(referenced)} "
          f"· orphaned: {len(orphans)}")
    top = sorted(song_rows, key=lambda s: -s["notes"])[:5]
    for s in top:
        print(f"  {s['path']}: {s['clips']} clips · {s['notes']} notes · fw {s['firmware']}")


if __name__ == "__main__":
    main(sys.argv[1])
