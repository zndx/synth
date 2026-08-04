"""Agenda — the sequential FSM over provisioning/work items.

Vocabulary from the cyberphy converge engine: the engine DETECTS and
VERIFIES; `manual` items are executed by a human and never remediated
silently. Items are projections of unsatisfied model constraints — the
two seed items realize the census provisioning preconditions on the
RealtimeMidi interface (docs/scratch/2026-08-04/033448_studio_sector_census.md).

Probes are evidence-based and fail honest: a probe that observes nothing
reports `unverified` with its evidence string; it never fakes satisfied.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from synth.engine import transport as dt

# Engine restarts must not wipe provisioning attestations/evidence.
_STATE_FILE = Path(__file__).resolve().parents[3] / "build" / "agenda_state.json"

PENDING = "pending"
SATISFIED = "satisfied"
UNVERIFIED = "unverified"


@dataclass
class AgendaEntry:
    id: str
    title: str
    detail: str
    kind: str                     # manual | auto | approval
    target: list[str]
    state: str = PENDING
    evidence: str = ""
    probe: Callable[[], tuple[str, str]] | None = field(default=None, repr=False)


def _probe_clock(transport: dt.DelugeTransport) -> tuple[str, str]:
    """Send MIDI Start, listen for the device's own clock ticks (0xF8),
    then send Stop. Ticks flowing back = receive-clock is on AND playback
    engaged — closed-loop evidence."""
    heard = transport.send_and_listen(bytes([0xFA]), cable=0, listen_s=1.5)
    transport.send(bytes([0xFC]), cable=0)
    ticks = heard.count(0xF8)
    if ticks >= 4:
        return SATISFIED, f"transport engaged — {ticks} clock ticks heard after Start"
    if heard:
        return UNVERIFIED, f"no clock ticks; heard {len(heard)} other bytes ({heard[:12].hex(' ')}…)"
    return UNVERIFIED, "silence after Start — clock input likely still off (SETTINGS > MIDI > CLOCK)"


def _probe_follow(transport: dt.DelugeTransport) -> tuple[str, str]:
    """Send a CC on channel 1 and listen for MIDI Follow's feedback echo.
    Weaker than the clock probe — feedback depends on an active clip —
    so silence stays `unverified` rather than failing the item."""
    heard = transport.send_and_listen(bytes([0xB0, 0x07, 0x64]), cable=0, listen_s=1.0)
    if any(b & 0xF0 == 0xB0 for b in heard):
        return SATISFIED, f"CC feedback observed ({heard[:12].hex(' ')}…)"
    return UNVERIFIED, (
        "no CC feedback — either Follow is off (SETTINGS > MIDI > FOLLOW) "
        "or no clip is active; confirm manually if the device is set"
    )


class AgendaRegistry:
    def __init__(self, transport: dt.DelugeTransport) -> None:
        self.items: list[AgendaEntry] = [
            AgendaEntry(
                id="midi-follow-channel-a",
                title="Enable MIDI Follow — channel A = 1",
                detail=(
                    "Routes engine notes/CCs to the active clip's instrument. "
                    "Flash-backed device setting; one-time per device. Model: "
                    "provisioning precondition on the RealtimeMidi interface. "
                    "On the 7-seg the menu shows FOLO; set CHANNEL A to 1 "
                    "(community firmware; see MIDI Follow docs)."
                ),
                kind="manual",
                target=["SETTINGS", "MIDI", "MIDI-FOLLOW", "CHANNEL"],
                probe=lambda: _probe_follow(transport),
            ),
            AgendaEntry(
                id="midi-clock-input",
                title="Enable MIDI clock input",
                detail=(
                    "Lets engine Start/Stop (0xFA/0xFC) drive the transport. "
                    "Flash-backed device setting; one-time per device. Model: "
                    "provisioning precondition on the RealtimeMidi interface. "
                    "Manual: \"CLOCk IN — MIDI beat clock input ON or OFF\" "
                    "(Guidebook 4.0, MIDI Settings; 7-seg shows CLK > IN)."
                ),
                kind="manual",
                target=["SETTINGS", "MIDI", "CLOCK", "INPUT"],
                probe=lambda: _probe_clock(transport),
            ),
        ]
        self._restore()

    def _restore(self) -> None:
        try:
            saved = json.loads(_STATE_FILE.read_text())
        except (OSError, ValueError):
            return
        for item in self.items:
            if state := saved.get(item.id):
                item.state = state.get("state", item.state)
                item.evidence = state.get("evidence", item.evidence)

    def _persist(self) -> None:
        _STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        _STATE_FILE.write_text(json.dumps(
            {i.id: {"state": i.state, "evidence": i.evidence} for i in self.items},
            indent=2,
        ))

    def get(self, item_id: str) -> AgendaEntry | None:
        return next((i for i in self.items if i.id == item_id), None)

    @property
    def current(self) -> str:
        return next((i.id for i in self.items if i.state != SATISFIED), "")

    def probe(self, item_id: str) -> AgendaEntry | None:
        item = self.get(item_id)
        if item is None:
            return None
        if item.probe is not None:
            item.state, item.evidence = item.probe()
            self._persist()
        return item

    def confirm(self, item_id: str, satisfied: bool) -> AgendaEntry | None:
        item = self.get(item_id)
        if item is None:
            return None
        item.state = SATISFIED if satisfied else PENDING
        if satisfied and not item.evidence:
            item.evidence = "human attestation"
        self._persist()
        return item
