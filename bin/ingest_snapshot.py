#!/usr/bin/env python3
"""Ingest an SD-card snapshot ZIP into the survey store.

Protocol (RH 2026-08-09): content-addressed blobs on rustfs
(s3://synth-card/cas/<aa>/<sha256>.zst — stored once, dedup by key),
manifests as an Iceberg table (card.files, warehouse on rustfs, catalog
in the devenv postgres). One ingest = one Iceberg snapshot = one survey;
'current' is the latest snapshot, history is time travel, deltas are the
changelog between snapshots. Postgres stays administrative (catalog
only) — bulk never touches it.

Also emits build/reference/card-index.json — a derived tree the gateway
serves when the card itself defers (the Files page's offline atlas).

Usage: uv run python bin/ingest_snapshot.py /raid/build/synth/snapshots/2026-08-03-2031.zip
Snapshot label = filename stem (timestamp format YYYY-MM-DD-HHMM).
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import s3fs
import zstandard

BUCKET = "synth-card"
JUNK_PARTS = {"__MACOSX", ".Spotlight-V100", ".fseventsd", ".Trashes",
              ".Trash-1000", "System Volume Information"}


def s3() -> s3fs.S3FileSystem:
    return s3fs.S3FileSystem(
        key=os.environ["RUSTFS_ACCESS_KEY"],
        secret=os.environ["RUSTFS_SECRET_KEY"],
        endpoint_url=f"http://{os.environ.get('RUSTFS_ADDRESS', '127.0.0.1:9000')}",
    )


def catalog():
    from pyiceberg.catalog.sql import SqlCatalog
    db_url = os.environ.get("DATABASE_URL",
                            "postgresql://127.0.0.1:5566/synth")
    db_url = db_url.replace("postgres://", "postgresql+psycopg2://").replace(
        "postgresql://", "postgresql+psycopg2://").split("?")[0]
    return SqlCatalog(
        "synth",
        uri=db_url,
        warehouse=f"s3://{BUCKET}/warehouse",
        **{
            "s3.endpoint": f"http://{os.environ.get('RUSTFS_ADDRESS', '127.0.0.1:9000')}",
            "s3.access-key-id": os.environ["RUSTFS_ACCESS_KEY"],
            "s3.secret-access-key": os.environ["RUSTFS_SECRET_KEY"],
        },
    )


def files_table(cat):
    import pyarrow as pa
    schema = pa.schema([
        ("survey_label", pa.string()),
        ("taken_at", pa.timestamp("us", tz="UTC")),
        ("path", pa.string()),
        ("is_dir", pa.bool_()),
        ("size", pa.int64()),
        ("fat_mtime", pa.timestamp("us", tz="UTC")),
        ("sha256", pa.string()),
    ])
    cat.create_namespace_if_not_exists("card")
    try:
        return cat.load_table("card.files"), schema
    except Exception:
        return cat.create_table("card.files", schema=schema), schema


def main(zip_path: str) -> None:
    label = Path(zip_path).stem
    taken_at = datetime.strptime(label, "%Y-%m-%d-%H%M").replace(
        tzinfo=timezone.utc)

    fs = s3()
    if not fs.exists(BUCKET):
        fs.mkdir(BUCKET)
    cctx = zstandard.ZstdCompressor(level=6)

    z = zipfile.ZipFile(zip_path)
    rows: list[dict] = []
    dirs: set[str] = set()
    new_blobs = dup_blobs = 0
    new_bytes = stored_bytes = 0

    for info in z.infolist():
        parts = [p for p in info.filename.split("/") if p]
        if not parts or any(p in JUNK_PARTS or p.startswith("._") for p in parts):
            continue
        parts = parts[1:]  # strip the snapshot's top-level folder
        if not parts:
            continue
        card_path = "/" + "/".join(parts)
        mtime = datetime(*info.date_time, tzinfo=timezone.utc)
        for d in range(1, len(parts)):
            dirs.add("/" + "/".join(parts[:d]))
        if info.is_dir():
            dirs.add(card_path)
            continue
        data = z.read(info)
        sha = hashlib.sha256(data).hexdigest()
        key = f"{BUCKET}/cas/{sha[:2]}/{sha}.zst"
        if not fs.exists(key):
            packed = cctx.compress(data)
            with fs.open(key, "wb") as f:
                f.write(packed)
            new_blobs += 1
            new_bytes += len(data)
            stored_bytes += len(packed)
        else:
            dup_blobs += 1
        rows.append({"survey_label": label, "taken_at": taken_at,
                     "path": card_path, "is_dir": False,
                     "size": info.file_size, "fat_mtime": mtime,
                     "sha256": sha})

    for d in sorted(dirs):
        rows.append({"survey_label": label, "taken_at": taken_at,
                     "path": d, "is_dir": True, "size": 0,
                     "fat_mtime": None, "sha256": None})

    import pyarrow as pa
    cat = catalog()
    table, schema = files_table(cat)
    table.append(pa.Table.from_pylist(rows, schema=schema))

    # Derived offline atlas for the gateway/Files page.
    tree: dict[str, list] = {}
    for r in rows:
        parent = r["path"].rsplit("/", 1)[0] or "/"
        tree.setdefault(parent, []).append(
            {"name": r["path"].rsplit("/", 1)[1], "dir": r["is_dir"],
             "size": r["size"]})
    for entries in tree.values():
        entries.sort(key=lambda e: (not e["dir"], e["name"].lower()))
    index = {"survey": label, "taken_at": taken_at.isoformat(), "tree": tree}
    out = Path(__file__).resolve().parents[1] / "build" / "reference" / "card-index.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(index))

    print(f"survey {label}: {sum(1 for r in rows if not r['is_dir'])} files, "
          f"{len(dirs)} dirs")
    print(f"blobs: {new_blobs} new ({new_bytes/1e6:.1f} MB → "
          f"{stored_bytes/1e6:.1f} MB zstd), {dup_blobs} deduplicated")
    print(f"iceberg snapshot appended to card.files; atlas → {out.name}")


if __name__ == "__main__":
    main(sys.argv[1])
