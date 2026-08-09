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
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from synth.engine import transport as dt

if TYPE_CHECKING:
    from synth.engine.observe import RoomObserver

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


def _probe_channel_voice(transport: dt.DelugeTransport, observer: "RoomObserver | None",
                         wire_ch: int, note: int) -> tuple[str, str]:
    """Play one note on a channel and ask the ROOM whether a voice
    answered — the acoustic sibling of the CC/clock probes. Also
    characterizes the voice (percussive vs sustained) from the decay."""
    if observer is None:
        return UNVERIFIED, "no ear wired into the engine"
    if not observer.status()["active"]:
        return UNVERIFIED, "ear not attached — share a mic on /observe first"
    floor = observer.status()["peak"]
    transport.send(bytes([0x90 | wire_ch, note, 120]), 0)
    time.sleep(0.12)
    transport.send(bytes([0x90 | wire_ch, note, 0]), 0)
    time.sleep(0.5)
    peak = observer.status()["peak"]
    time.sleep(0.7)
    tail = observer.status()["rms"]
    if peak > max(floor * 3, floor + 0.004):
        character = "percussive" if tail < peak * 0.35 else "sustained"
        return SATISFIED, (f"device ch{wire_ch + 1} answered note {note} — {character} "
                           f"(peak {peak:.4f} over floor {floor:.4f})")
    return UNVERIFIED, (f"no voice on device ch{wire_ch + 1} "
                        f"(peak {peak:.4f}, floor {floor:.4f}) — clip missing or unbound")


class AgendaRegistry:
    def __init__(self, transport: dt.DelugeTransport,
                 observer: "RoomObserver | None" = None) -> None:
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
            # ── Kit-selection flow (2026-08-09): three voices, then the
            # song the Deluge keeps. Acoustic probes verify by ear.
            AgendaEntry(
                id="kit-clip",
                title="Create a kit clip (drums live here)",
                detail=(
                    "In song view: create a new clip and make it a KIT clip "
                    "(clip type button). Leave it the active clip. The probe "
                    "plays row 36 and asks the room whether a percussive "
                    "voice answers."
                ),
                kind="manual",
                target=[],
                probe=lambda: _probe_channel_voice(transport, observer, 0, 36),
            ),
            AgendaEntry(
                id="kit-browser",
                title="Open the kit load browser",
                detail=(
                    "With the kit clip active: press LOAD so the preset "
                    "browser shows a kit name on the display. From here the "
                    "ENGINE drives — it steps presets with the select knob, "
                    "auditions each by tapping pads, and scores them by ear "
                    "against the Hearing Damage palette."
                ),
                kind="manual",
                target=[],
            ),
            AgendaEntry(
                id="kit-audition",
                title="Engine auditions kits by ear",
                detail=(
                    "Automated: select-knob steps, pad taps, mic listening. "
                    "Scores decay/brightness/dryness per preset; produces a "
                    "ranked shortlist as evidence. Target profile: dry "
                    "chesty kick, tight no-ring snare, close crisp hats."
                ),
                kind="auto",
                target=[],
            ),
            AgendaEntry(
                id="kit-bless",
                title="Bless the winning kit",
                detail=(
                    "Human veto point: the engine names its pick with "
                    "runner-ups; you approve (it presses confirm) or call a "
                    "different winner from the shortlist."
                ),
                kind="approval",
                target=[],
            ),
            AgendaEntry(
                id="bass-clip",
                title="Bass clip ready (select it, then probe)",
                detail=(
                    "Follow routing does the work: SELECT the bass clip so "
                    "it is active, then probe — a low note via Follow must "
                    "answer. Record passes run one clip at a time, so no "
                    "channel bind is needed."
                ),
                kind="manual",
                target=[],
                probe=lambda: _probe_channel_voice(transport, observer, 0, 38),
            ),
            AgendaEntry(
                id="pad-clip",
                title="Pad clip ready (select it, then probe)",
                detail=(
                    "Same flow: SELECT the pad clip so it is active, then "
                    "probe — a sustained mid tone via Follow must answer."
                ),
                kind="manual",
                target=[],
                probe=lambda: _probe_channel_voice(transport, observer, 0, 58),
            ),
            AgendaEntry(
                id="record-takes",
                title="Record the takes into the clips",
                detail=(
                    "Per instrument: arm record, launch the clip, engine "
                    "performs the verse take (grooves/take-verse-*.json) "
                    "locked to its clock. The clip captures real notes."
                ),
                kind="manual",
                target=[],
            ),
            AgendaEntry(
                id="save-song",
                title="SAVE — the Deluge keeps the song",
                detail=(
                    "The engine presses SAVE over HID; the device serializes "
                    "the song (captured notes + full instrument definitions) "
                    "to the card. Acceptance: reload it later and press play "
                    "with the engine silent — the room plays our composition."
                ),
                kind="approval",
                target=[],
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
