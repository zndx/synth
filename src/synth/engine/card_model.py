"""CardModel — the retained card served instantly, verified politely.

DeviceModel L1 in operation: listings answer from the latest ingested
survey (build/reference/card-index.json, written by bin/ingest_snapshot)
with zero device contact; a background best-effort check then consults
the Deluge and the freshness field reports what actually happened:

  snapshot            atlas only; no live check yet attempted/possible
  verifying           atlas served; a live check is in flight
  confirmed           live check matched the atlas
  updated             live check differed; the live listing now serves
  device-unreachable  live check failed; atlas stands, retry later

Verification is per-path, deduplicated, and rate-limited — the card is
consulted deliberately, never hammered.
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from pathlib import Path

from synth.engine import transport as dt

log = logging.getLogger("synth.engine")

_ATLAS = Path(__file__).resolve().parents[3] / "build" / "reference" / "card-index.json"
_RECHECK_SECONDS = 300.0   # a settled verdict holds this long


class CardModel:
    def __init__(self, fs: dt.SmSysex, screen=None) -> None:
        self._fs = fs
        self._screen = screen                       # ScreenBroadcaster, for quiet
        self._survey = ""
        self._atlas: dict[str, list[dict]] = {}
        self._live: dict[str, dict] = {}            # path -> verdict record
        self._pending: set[str] = set()
        self._load_atlas()

    def _load_atlas(self) -> None:
        try:
            index = json.loads(_ATLAS.read_text())
            self._survey = index.get("survey", "")
            self._atlas = index.get("tree", {})
            log.info("card atlas loaded: survey %s (%d dirs)",
                     self._survey, len(self._atlas))
        except (OSError, ValueError):
            log.warning("no card atlas at %s — listings will be live-only", _ATLAS)

    def listing(self, path: str) -> dict:
        norm = path.rstrip("/") or "/"
        verdict = self._live.get(norm)
        if verdict and time.monotonic() - verdict["at_mono"] < _RECHECK_SECONDS:
            return {"entries": verdict["entries"], "survey": self._survey,
                    "freshness": verdict["freshness"],
                    "verified_at": verdict["at_wall"]}
        entries = self._atlas.get(norm, [])
        freshness = "verifying" if self._begin_verify(norm) else "snapshot"
        # A stale verdict outranks the atlas only when it carries content —
        # never let an old empty/partial read shadow a populated atlas.
        if verdict and (verdict["entries"] or not entries):
            return {"entries": verdict["entries"], "survey": self._survey,
                    "freshness": freshness, "verified_at": verdict["at_wall"]}
        return {"entries": entries, "survey": self._survey,
                "freshness": freshness, "verified_at": 0}

    def _begin_verify(self, norm: str) -> bool:
        if norm in self._pending:
            return True
        if dt.find_deluge_card() is None:
            return False
        self._pending.add(norm)
        asyncio.get_event_loop().create_task(self._verify(norm))
        return True

    async def _verify(self, norm: str) -> None:
        try:
            if self._screen is not None:
                self._screen.pause()
            try:
                raw = await asyncio.to_thread(self._fs.dir, norm)
            finally:
                if self._screen is not None:
                    self._screen.resume()
            live = sorted(
                ({"name": e.get("name", ""), "dir": bool(e.get("attr", 0) & 0x10),
                  "size": e.get("size", 0)}
                 for e in raw
                 if not e.get("name", "").startswith("._") and e.get("name") not in
                 (".Spotlight-V100", ".fseventsd", ".Trashes", ".Trash-1000",
                  "System Volume Information")),
                key=lambda x: (not x["dir"], x["name"].lower()))
            atlas = self._atlas.get(norm, [])
            # Belief-update policy: smsysex dir can return empty/partial
            # pages under load WITHOUT erroring. An implausible shrink
            # (empty where the atlas is populated, or < half) is treated
            # as an untrustworthy read — belief stands, retry later.
            implausible = atlas and (not live or len(live) < len(atlas) / 2)
            if implausible:
                self._live[norm] = {
                    "entries": atlas, "freshness": "device-unreachable",
                    "at_mono": time.monotonic(), "at_wall": int(time.time()),
                }
                log.info("card verify implausible at %s (atlas %d, device %d)"
                         " — belief stands", norm, len(atlas), len(live))
                return
            same = {(e["name"], e["dir"], e["size"]) for e in atlas} == \
                   {(e["name"], e["dir"], e["size"]) for e in live}
            self._live[norm] = {
                "entries": live, "freshness": "confirmed" if same else "updated",
                "at_mono": time.monotonic(), "at_wall": int(time.time()),
            }
            if not same:
                log.info("card drift at %s: atlas %d entries, device %d",
                         norm, len(atlas), len(live))
        except dt.DelugeFsError as err:
            self._live[norm] = {
                "entries": self._atlas.get(norm, []),
                "freshness": "device-unreachable",
                "at_mono": time.monotonic(), "at_wall": int(time.time()),
            }
            log.info("card verify deferred at %s: %s", norm, err)
        finally:
            self._pending.discard(norm)
