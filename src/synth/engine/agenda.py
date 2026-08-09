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
    # Display-transition trigger: (state, text_tail) -> should auto-probe?
    watch: Callable[[str, str], bool] | None = field(default=None, repr=False)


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


def _probe_card_quiet(transport: dt.DelugeTransport) -> tuple[str, str]:
    """Objective 'card-quiet': one tiny fs op, timed. The card defers
    smsysex behind sample streaming; a fast answer means a synth-only
    (or blank) song is loaded and transfers will fly."""
    fs = dt.SmSysex(transport)
    t0 = time.time()
    try:
        fs._ensure_session()
        fs._rpc("dir", {"dir": {"path": "/", "offset": 0, "lines": 1}},
                timeout=4.0)
        elapsed = time.time() - t0
        if elapsed < 1.5:
            return SATISFIED, f"card quiet — fs op in {elapsed:.2f}s"
        return UNVERIFIED, (f"card sluggish ({elapsed:.1f}s) — a sample-"
                            "backed song is likely loaded")
    except dt.DelugeFsError:
        return UNVERIFIED, "card busy — no fs reply (sample-backed song loaded?)"


def _probe_transfer(transport: dt.DelugeTransport, device_path: str,
                    scratch_path: str) -> tuple[str, str]:
    """Transfer observation (scratch → current promotion): stream the
    device file back and sha-compare against the staged scratch copy."""
    import hashlib
    scratch = Path(scratch_path)
    if not scratch.is_file():
        return UNVERIFIED, f"nothing staged at {scratch_path}"
    want = hashlib.sha256(scratch.read_bytes()).hexdigest()
    fs = dt.SmSysex(transport)
    try:
        data = fs.read_all(device_path, first_timeout=10.0, block_timeout=5.0)
    except dt.DelugeFsError as err:
        return UNVERIFIED, f"device copy unreadable: {err}"
    got = hashlib.sha256(data).hexdigest()
    if got == want:
        return SATISFIED, (f"sha verified on device ({len(data)} bytes) — "
                           "scratch promoted to current")
    return UNVERIFIED, f"sha mismatch: device {got[:12]} vs scratch {want[:12]}"


def _probe_display_shows(transport: dt.DelugeTransport, token: str,
                         seconds: float = 4.0) -> tuple[str, str]:
    """The engine's own eyes as an agenda probe: watch the 7-seg via the
    transport and look for `token` in the (possibly scrolling) text."""
    from synth.engine.sevenseg import decode_window
    seen: list[str] = []
    deadline = time.time() + seconds
    while time.time() < deadline:
        frame = transport.seven_seg()
        if frame:
            window = decode_window(frame).strip()
            if window and (not seen or seen[-1] != window):
                seen.append(window)
            if token in window or token in "".join(seen[-6:]):
                return SATISFIED, f"display shows {token!r} (windows {seen[-4:]})"
        time.sleep(0.2)
    return UNVERIFIED, f"{token!r} not seen — display read {seen[-6:] or 'nothing'}"


def _probe_room_playing(observer: "RoomObserver | None",
                        bpm: float) -> tuple[str, str]:
    """The finale's witness: the ear must hear the room pulsing near the
    composition's tempo with real onset density — engine dark."""
    if observer is None or not observer.status()["active"]:
        return UNVERIFIED, "ear not attached — share a mic on /observe"
    s = observer.status()
    heard = s["estimated_bpm"]
    close = heard and abs(heard - bpm) < bpm * 0.06
    fold = heard and abs(heard - bpm * 1.5) < bpm * 0.09
    if s["onsets_per_minute"] >= 40 and (close or fold):
        return SATISFIED, (f"room playing — {heard:g} BPM heard vs {bpm:g} "
                           f"composed · {s['onsets_per_minute']:g} onsets/min")
    if s["onsets_per_minute"] >= 40:
        return UNVERIFIED, (f"room active ({s['onsets_per_minute']:g} onsets/min) "
                            f"but tempo {heard:g} doesn't match {bpm:g}")
    return UNVERIFIED, f"room quiet (rms {s['rms']:.3f}) — press play?"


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
                id="card-quiet",
                title="Card quiet (load a synth-only song)",
                detail=(
                    "The composer pipeline needs fast fs ops; a sample-"
                    "backed song keeps the card busy. Load SONG1001 (or any "
                    "synth-only/blank song). Probe times a tiny fs op."
                ),
                kind="manual",
                target=[],
                probe=lambda: _probe_card_quiet(transport),
                # Any sign the human changed songs: the NEW prompt, or a
                # 1001-ish window — the card's mood likely changed too.
                watch=lambda state, tail: state.startswith("prompt:NEW")
                or "1001" in tail or state == "static:NEW",
            ),
            AgendaEntry(
                id="transfer-song1010",
                title="Transfer SONG1010 to the device",
                detail=(
                    "The engine writes build/scratch/SONG1010.XML (our "
                    "composition in your KIT016 donor) to /SONGS/ over USB. "
                    "Probe streams it back and sha-verifies — the transfer "
                    "OBSERVATION that promotes scratch to current."
                ),
                kind="auto",
                target=[],
                probe=lambda: _probe_transfer(
                    transport, "/SONGS/SONG1010.XML",
                    "build/scratch/SONG1010.XML"),
            ),
            AgendaEntry(
                id="load-song1010",
                title="Load SONG1010 on the device",
                detail=(
                    "LOAD, browse to SONG1010, confirm. The probe is the "
                    "engine's own eyes: the display must show 1010."
                ),
                kind="manual",
                target=[],
                probe=lambda: _probe_display_shows(transport, "1010"),
                watch=lambda state, tail: "1010" in tail,
            ),
            AgendaEntry(
                id="hear-the-song",
                title="Press play — the Deluge performs our song",
                detail=(
                    "Engine dark. The device plays the composition from its "
                    "own memory. The ear verifies: onset density plus tempo "
                    "at (or the 1.5x fold of) 116 BPM."
                ),
                kind="approval",
                target=[],
                probe=lambda: _probe_room_playing(observer, 116.0),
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

    async def on_display(self, state: str, tail: str) -> None:
        """DisplayWatcher hook: when the focal item's watch predicate
        matches a display transition, auto-run its probe (edge-triggered,
        rate-limited) — the human's device gesture advances the agenda
        with no tap. Probes block (fs/display I/O); run off-loop."""
        import asyncio
        import time as _time
        item = self.get(self.current)
        if item is None or item.watch is None or item.probe is None:
            return
        try:
            if not item.watch(state, tail):
                return
        except Exception:
            return
        now = _time.monotonic()
        if now - getattr(self, "_last_auto", 0.0) < 10.0:
            return
        self._last_auto = now
        await asyncio.to_thread(self.probe, item.id)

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
