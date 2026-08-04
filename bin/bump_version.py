#!/usr/bin/env python3
"""Bump the project version everywhere it is mirrored (stdlib-only).

Mirrors: pyproject.toml, config/base.conf, src/synth/__init__.py,
zarf/zarf.yaml, zarf/artifacts.manifest.json (package name).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


def sub_file(path: Path, pattern: str, replacement: str) -> None:
    text = path.read_text()
    new, count = re.subn(pattern, replacement, text, count=1)
    if count != 1:
        raise SystemExit(f"DENY: expected exactly one version site in {path}, found {count}")
    path.write_text(new)
    print(f"bumped {path.relative_to(ROOT)}")


def main() -> int:
    if len(sys.argv) != 2 or not SEMVER.match(sys.argv[1]):
        raise SystemExit(f"usage: {sys.argv[0]} <MAJOR.MINOR.PATCH>")
    v = sys.argv[1]

    sub_file(ROOT / "pyproject.toml", r'(?m)^version = "[^"]+"', f'version = "{v}"')
    sub_file(ROOT / "config" / "base.conf", r'(?m)^  version = "[^"]+"', f'  version = "{v}"')
    sub_file(ROOT / "src" / "synth" / "__init__.py", r'__version__ = "[^"]+"', f'__version__ = "{v}"')
    sub_file(ROOT / "zarf" / "zarf.yaml", r"(?m)^  version: \S+", f"  version: {v}")
    sub_file(
        ROOT / "zarf" / "artifacts.manifest.json",
        r'"package": "zarf-package-synth-amd64-[^"]+\.tar\.zst"',
        f'"package": "zarf-package-synth-amd64-{v}.tar.zst"',
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
