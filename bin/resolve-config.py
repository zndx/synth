#!/usr/bin/env python3
"""Materialize config/base.conf into build/config/synth.env + synth.json.

- synth.env — flat SYNTH_* KEY=VALUE lines for shell/just consumers
  (suitable for `env -i` startup).
- synth.json — resolved tree for conftest (`just policy`) and preflight.

This is the only sanctioned way config leaves HOCON; nothing reads
base.conf ad hoc.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from pyhocon import ConfigFactory, ConfigTree

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "config" / "base.conf"
OUT_DIR = ROOT / "build" / "config"


def _flatten(tree: ConfigTree, prefix: str = "") -> dict[str, str]:
    flat: dict[str, str] = {}
    for key, value in tree.items():
        name = f"{prefix}_{key}" if prefix else key
        if isinstance(value, ConfigTree):
            flat.update(_flatten(value, name))
        elif value is None:
            continue
        else:
            flat[name.upper().replace("-", "_").replace(".", "_")] = str(value)
    return flat


def _to_plain(value):
    if isinstance(value, ConfigTree):
        return {k: _to_plain(v) for k, v in value.items()}
    return value


def main() -> int:
    if not BASE.is_file():
        print(f"DENY: missing {BASE}", file=sys.stderr)
        return 1

    config = ConfigFactory.parse_file(str(BASE), resolve=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    env_lines = [f"{k}={v}" for k, v in sorted(_flatten(config).items())]
    (OUT_DIR / "synth.env").write_text("\n".join(env_lines) + "\n")

    (OUT_DIR / "synth.json").write_text(
        json.dumps(_to_plain(config), indent=2, sort_keys=True) + "\n"
    )

    print(f"resolved {BASE.relative_to(ROOT)} -> {OUT_DIR.relative_to(ROOT)}/synth.{{env,json}}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
