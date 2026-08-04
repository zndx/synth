#!/usr/bin/env python3
"""Derive the complete Deluge settings-menu tree from the vendored firmware.

Sources (components/oss-deluge @ pinned gitlink):
  src/deluge/gui/ui/menus.cpp            — the menu composition (Submenu decls)
  src/deluge/gui/l10n/english.json       — full names (OLED)
  src/deluge/gui/l10n/seven_segment.json — 7-seg short-name overrides

Emits ui/src/lib/delugeMenuTree.ts — a generated, do-not-hand-edit module
(the projector pattern: model fragments are derived, never authored).

Cross-reference: Deluge Guidebook 4.0 ch. "Settings" (official 4.x menus);
community 1.3.0 source is authoritative for our device.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FW = ROOT / "components" / "oss-deluge"
MENUS = FW / "src" / "deluge" / "gui" / "ui" / "menus.cpp"
L10N = FW / "src" / "deluge" / "gui" / "l10n"
OUT = ROOT / "ui" / "src" / "lib" / "delugeMenuTree.ts"

# Vars referenced from menus.cpp but declared elsewhere (dynamic content).
KNOWN_EXTERNAL = {
    "devicesMenu": ("Devices", True),
    "runtimeFeatureSettingsMenu": ("Community Features", True),
}


def load_strings() -> tuple[dict, dict]:
    english = json.loads((L10N / "english.json").read_text())["strings"]
    seven = json.loads((L10N / "seven_segment.json").read_text())
    return english, seven.get("strings", {})


def top_level_chunks(src: str):
    """Yield top-level `Type name{...};` declaration chunks by brace count."""
    i, n = 0, len(src)
    while i < n:
        brace = src.find("{", i)
        if brace < 0:
            return
        line_start = src.rfind("\n", 0, brace) + 1
        head = src[line_start:brace]
        depth, j = 0, brace
        while j < n:
            if src[j] == "{":
                depth += 1
            elif src[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        yield head, src[line_start : j + 2]
        i = j + 1


def humanize(var: str) -> str:
    var = re.sub(r"(Submenu|Menu)$", "", var)
    return re.sub(r"(?<!^)(?=[A-Z])", " ", var).title()


def window4(name: str) -> str:
    """What the 4-char display shows: uppercase, decoder-visible chars only."""
    cleaned = re.sub(r"[^A-Z0-9 ]", "", name.upper()).strip()
    return cleaned[:4].strip()


def main() -> int:
    english, seven = load_strings()
    src = MENUS.read_text()

    decls: dict[str, dict] = {}
    for head, chunk in top_level_chunks(src):
        m = re.search(r"([\w:<>]+)\s+(\w+)\s*$", head.strip())
        if not m:
            continue
        typ, var = m.groups()
        keys = re.findall(r"STRING_FOR_\w+", chunk)
        container = "Submenu" in typ or "HorizontalMenu" in typ
        if not keys and not container:
            continue
        entry: dict = {"type": typ, "name_key": keys[0] if keys else None}
        if container:
            entry["children"] = [
                ref.split("::")[-1] for ref in re.findall(r"&([\w:]+)", chunk)
            ]
            # Nameless containers (HorizontalMenuGroup) are transparent
            # grouping constructs — inlined into their parent below.
            entry["group"] = not keys
        decls[var] = entry

    unresolved: list[str] = []

    def node_for(var: str, seen: tuple[str, ...]) -> dict:
        if var in seen:
            return {"id": humanize(var).upper(), "name": humanize(var), "short": ""}
        if var not in decls:
            label, dynamic = KNOWN_EXTERNAL.get(var, (humanize(var), False))
            if var not in KNOWN_EXTERNAL:
                unresolved.append(var)
            short = seven.get("STRING_FOR_" + re.sub(r"\W", "_", label).upper(), label)
            return {
                "id": label.upper(), "name": label,
                "short": window4(short), "dynamic": dynamic,
            }
        d = decls[var]
        name = english.get(d["name_key"], humanize(var)) if d["name_key"] else humanize(var)
        short = seven.get(d["name_key"], name) if d["name_key"] else name
        node = {"id": name.upper(), "name": name, "short": window4(short)}
        if "children" in d:
            children = []
            for c in d["children"]:
                child = node_for(c, seen + (var,))
                if child.pop("_inline", False):
                    children.extend(child.get("children", []))
                else:
                    children.append(child)
            node["children"] = children
        if d.get("group"):
            node["_inline"] = True
        return node

    # The menu system is a FOREST: one root per device context.
    # [SHIFT]+SELECT opens SETTINGS from anywhere; a bare SELECT press
    # opens the context editor root, resumed at the last-visited item.
    ROOTS = {
        "SETTINGS": "settingsRootMenu",
        "SONG": "soundEditorRootMenuSongView",
        "SYNTH": "soundEditorRootMenu",
        "KIT FX": "soundEditorRootMenuKitGlobalFX",
        "AUDIO": "soundEditorRootMenuAudioClip",
        "MIDI/CV": "soundEditorRootMenuMIDIOrCV",
        "PERFORM": "soundEditorRootMenuPerformanceView",
    }
    forest = {}
    for key, var in ROOTS.items():
        root = node_for(var, ())
        root["id"] = key
        forest[key] = root
    tree = forest["SETTINGS"]

    def count(node: dict) -> int:
        return 1 + sum(count(c) for c in node.get("children", []))

    sha = subprocess.run(
        ["git", "-C", str(FW), "rev-parse", "--short", "HEAD"],
        capture_output=True, text=True,
    ).stdout.strip() or "unknown"

    OUT.write_text(
        "// GENERATED — do not hand-edit. Regenerate: python3 bin/extract_menu_tree.py\n"
        f"// Derived: oss-deluge@{sha} src/deluge/gui/ui/menus.cpp +\n"
        "// l10n/english.json + l10n/seven_segment.json\n"
        "// Cross-reference: Deluge Guidebook 4.0 (official 4.x); community\n"
        "// 1.3.0 source is authoritative for this device.\n\n"
        "export interface MenuNode {\n"
        "  id: string;\n  name: string;\n"
        "  /** what the 4-char 7-seg window shows for this entry */\n"
        "  short: string;\n"
        "  /** contents populated at runtime on-device (not statically known) */\n"
        "  dynamic?: boolean;\n"
        "  children?: MenuNode[];\n"
        "}\n\n"
        "/** One root per device context — [SHIFT]+SELECT = SETTINGS from\n"
        " * anywhere; bare SELECT press = the context editor root, resumed\n"
        " * at the last-visited item. */\n"
        f"export const MENU_FOREST: Record<string, MenuNode> = {json.dumps(forest, indent=2)};\n\n"
        "export const SETTINGS_TREE: MenuNode = MENU_FOREST[\"SETTINGS\"];\n"
    )
    total = sum(count(r) for r in forest.values())
    print(f"wrote {OUT.relative_to(ROOT)} — {total} nodes across {len(forest)} roots (sha {sha})")
    for key, root in forest.items():
        print(f"  {key}: {count(root)} nodes")
    if unresolved:
        print(f"unresolved external refs (emitted as leaves): {sorted(set(unresolved))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
