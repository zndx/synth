#!/usr/bin/env python3
"""Preflight validation of the materialized config (deny/warn taxonomy).

Mirrors policy/environment/synth.rego so the same gates hold in-process
(here) and in the conftest gate (`just policy`). Deny = blocking, exit 1;
warn = advisory. Every message names its remediation.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESOLVED = ROOT / "build" / "config" / "synth.json"

ENGINE_LATTICE_PORT = 50351  # gaius 50051 · aegir 50151 · atelier 50251 · synth 50351


def main() -> int:
    denies: list[str] = []
    warns: list[str] = []

    if not RESOLVED.is_file():
        print("DENY: build/config/synth.json missing — run: just resolve-config")
        return 1

    cfg = json.loads(RESOLVED.read_text()).get("synth", {})

    port = cfg.get("engine", {}).get("grpc", {}).get("port")
    if not isinstance(port, int) or not (1024 <= port <= 65535):
        denies.append(f"engine.grpc.port invalid ({port!r}) — set a 1024-65535 port in config/base.conf")
    elif port != ENGINE_LATTICE_PORT:
        warns.append(
            f"engine.grpc.port {port} deviates from the synth lattice claim "
            f"{ENGINE_LATTICE_PORT} — collisions likely on the shared host"
        )

    db_url = cfg.get("db", {}).get("url")
    if not isinstance(db_url, str) or not db_url.startswith("postgres"):
        denies.append(f"db.url invalid ({db_url!r}) — expected postgres://… (see devenv.nix DATABASE_URL)")

    qdrant = cfg.get("qdrant", {})
    if qdrant.get("http_port") == qdrant.get("grpc_port"):
        denies.append("qdrant http_port and grpc_port collide — fix config/base.conf")

    rustfs = cfg.get("rustfs", {})
    if rustfs.get("access_key") == "rustfsadmin" or rustfs.get("secret_key") == "rustfsadmin":
        warns.append(
            "rustfs credentials are the rustfsadmin defaults — fine locally; "
            "override via secretspec (RUSTFS_ACCESS_KEY/RUSTFS_SECRET_KEY) anywhere shared"
        )

    for msg in warns:
        print(f"WARN: {msg}")
    for msg in denies:
        print(f"DENY: {msg}")
    if denies:
        return 1
    print(f"PASS: preflight ok ({len(warns)} warning{'s' if len(warns) != 1 else ''})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
