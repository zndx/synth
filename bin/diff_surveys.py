#!/usr/bin/env python3
"""Diff two card surveys — the delta protocol's readout.

Compares layout manifests (card.files) between surveys by content
identity (sha256), so a byte change or a move both register: added,
removed, modified, moved. Directories excluded; junk filtered at ingest.

Usage: uv run python bin/diff_surveys.py 2026-08-03-2031 2026-08-09-1008_MDT
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ingest_snapshot import catalog


def load(cat, label: str) -> dict[str, str]:
    rows = cat.load_table("card.files").scan(
        row_filter=f"survey_label == '{label}'",
        selected_fields=("path", "is_dir", "sha256"),
    ).to_arrow().to_pylist()
    return {r["path"]: r["sha256"] for r in rows if not r["is_dir"]}


def main(a_label: str, b_label: str) -> None:
    cat = catalog()
    a, b = load(cat, a_label), load(cat, b_label)
    a_paths, b_paths = set(a), set(b)

    added = sorted(b_paths - a_paths)
    removed = sorted(a_paths - b_paths)
    modified = sorted(p for p in (a_paths & b_paths) if a[p] != b[p])

    # Moves: a removed sha reappearing under a new path (same content).
    a_by_sha: dict[str, list[str]] = {}
    for p in removed:
        a_by_sha.setdefault(a[p], []).append(p)
    moves, real_added = [], []
    for p in added:
        srcs = a_by_sha.get(b[p])
        (moves.append((srcs[0], p)) if srcs else real_added.append(p))
    moved_srcs = {src for src, _ in moves}
    real_removed = [p for p in removed if p not in moved_srcs]

    def show(title, items, fmt=lambda x: x, cap=40):
        print(f"\n{title} ({len(items)})")
        for it in items[:cap]:
            print("  ", fmt(it))
        if len(items) > cap:
            print(f"   … +{len(items) - cap} more")

    print(f"═══ {a_label} → {b_label} ═══")
    show("＋ added", real_added)
    show("－ removed", real_removed)
    show("~ modified", modified)
    show("→ moved", moves, fmt=lambda m: f"{m[0]}  →  {m[1]}")

    # The weekend's saves: new/changed SONGS are the injector's donors.
    new_songs = sorted({p for p in real_added + modified
                        if p.startswith("/SONGS/")})
    if new_songs:
        print(f"\n★ songs added/changed this delta ({len(new_songs)}):")
        for p in new_songs:
            print("   ", p)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
