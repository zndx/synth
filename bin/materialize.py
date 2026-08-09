#!/usr/bin/env python3
"""Materialize a survey subtree from the store — the archive's door.

Layout is the Deluge's contract (songs resolve samples BY PATH), so a
snapshot must round-trip: survey + path prefix → a real directory tree,
byte-faithful, suitable for copying straight onto a card.

Usage:
  uv run python bin/materialize.py 2026-08-03-2031 /SONGS out/
  uv run python bin/materialize.py 2026-08-03-2031 / out/full-card/
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import s3fs
import zstandard

BUCKET = "synth-card"

if __name__ == "__main__":
    label, prefix, dest = sys.argv[1], sys.argv[2], sys.argv[3]
    fs = s3fs.S3FileSystem(
        key=os.environ["RUSTFS_ACCESS_KEY"],
        secret=os.environ["RUSTFS_SECRET_KEY"],
        endpoint_url=f"http://{os.environ.get('RUSTFS_ADDRESS', '127.0.0.1:9000')}",
    )
    sys.path.insert(0, str(Path(__file__).parent))
    from ingest_snapshot import catalog  # reuse the configured catalog

    table = catalog().load_table("card.files")
    rows = table.scan(
        row_filter=f"survey_label == '{label}'").to_arrow().to_pylist()
    dctx = zstandard.ZstdDecompressor()
    out_root = Path(dest)
    wrote = 0
    total = 0
    norm_prefix = prefix.rstrip("/") or "/"
    for r in rows:
        if r["is_dir"] or not r["sha256"]:
            continue
        if norm_prefix != "/" and not (
                r["path"] == norm_prefix or r["path"].startswith(norm_prefix + "/")):
            continue
        target = out_root / r["path"].lstrip("/")
        target.parent.mkdir(parents=True, exist_ok=True)
        sha = r["sha256"]
        with fs.open(f"{BUCKET}/cas/{sha[:2]}/{sha}.zst", "rb") as f:
            data = dctx.decompress(f.read())
        target.write_bytes(data)
        wrote += 1
        total += len(data)
    print(f"materialized {wrote} files ({total/1e6:.1f} MB) "
          f"from survey {label} under {norm_prefix} → {out_root}")
