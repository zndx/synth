#!/usr/bin/env python3
"""Closure gate for the synth zarf package (stdlib-only, cyberphy pattern).

Verifies at BUILD time — never at deploy time in the air gap — that:
  1. the package declared in artifacts.manifest.json exists,
  2. it fits the size budget (deny over budget, warn over the warn line),
  3. it CONTAINS SBOMs (asserts the sboms entry; catches --skip-sbom —
     the assertion the older repos lack),
  4. every declared package_image appears in the package's zarf.yaml.

Emits `<package>.closure.json` beside the package — committed per release
as provenance (house standard).

Requires GNU tar with zstd support (present in the devenv toolchain).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ZARF_DIR = Path(__file__).resolve().parents[1]
MANIFEST = ZARF_DIR / "artifacts.manifest.json"


def fail(msg: str) -> int:
    print(f"DENY: {msg}")
    return 1


def tar_zst_list(package: Path) -> list[str]:
    out = subprocess.run(
        ["tar", "--zstd", "-tf", str(package)],
        check=True, capture_output=True, text=True,
    )
    return out.stdout.splitlines()


def tar_zst_read(package: Path, member: str) -> str:
    out = subprocess.run(
        ["tar", "--zstd", "-xOf", str(package), member],
        check=True, capture_output=True, text=True,
    )
    return out.stdout


def main() -> int:
    if not MANIFEST.is_file():
        return fail(f"missing {MANIFEST} — the closure law needs a declared manifest")
    manifest = json.loads(MANIFEST.read_text())
    if manifest.get("schema") != "synth/artifacts.manifest/v1":
        return fail(f"unexpected manifest schema {manifest.get('schema')!r}")

    package = ZARF_DIR / manifest["package"]
    if not package.is_file():
        return fail(f"package {package.name} not built — run: just zarf-build")

    size = package.stat().st_size
    budget = manifest["size_budget_bytes"]
    warn_line = manifest.get("size_warn_bytes", budget)
    if size > budget:
        return fail(f"package {size} bytes exceeds budget {budget} — trim components or raise the budget deliberately")
    if size > warn_line:
        print(f"WARN: package {size} bytes is over the warn line {warn_line} (budget {budget})")

    entries = tar_zst_list(package)
    sbom_present = any("sbom" in e for e in entries)
    if not sbom_present:
        return fail("no SBOM entry in the package — it was built with --skip-sbom; rebuild without it (SBOMs are REQUIRED)")

    declared = manifest.get("package_images", [])
    missing: list[str] = []
    if declared:
        pkg_zarf_yaml = tar_zst_read(package, "zarf.yaml")
        missing = [img for img in declared if img not in pkg_zarf_yaml]
        if missing:
            return fail(f"declared package_images missing from the package: {missing}")

    sha256 = hashlib.sha256(package.read_bytes()).hexdigest()
    closure = {
        "package": package.name,
        "size_bytes": size,
        "sha256": sha256,
        "sbom_present": sbom_present,
        "images_declared": len(declared),
        "images_missing": missing,
        "size_budget_bytes": budget,
    }
    out = package.with_name(package.name + ".closure.json")
    out.write_text(json.dumps(closure, indent=2) + "\n")
    print(f"PASS: closure ok — {package.name} ({size} bytes, sha256 {sha256[:12]}…) -> {out.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
