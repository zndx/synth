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
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from synth.engine import transport as dt
from synth.engine.calibration import ObservationLedger

log = logging.getLogger("synth.engine")

if TYPE_CHECKING:
    from synth.engine.observe import RoomObserver

# Engine restarts must not wipe provisioning attestations/evidence.
_STATE_FILE = Path(__file__).resolve().parents[3] / "build" / "agenda_state.json"

PENDING = "pending"
SATISFIED = "satisfied"
UNVERIFIED = "unverified"
PARKED = "parked"      # obviated by another path; excluded from focus


@dataclass
class Item:
    """Atomic addressable content unit (FedWiki item; Aegir lineup/
    Aperture item, <=512 tokens). Instructions, observations, evidence
    and attestations all land as items."""
    kind: str      # instruction | observation | evidence | attestation
    content: str


@dataclass
class Step:
    """One discrete gesture. done_when is a display-evidence predicate
    (state, text_tail) the DisplayWatcher checks; when it fires the
    engine marks the step done and records the observation as an item."""
    instruction: str
    done_when: Callable[[str, str], bool] | None = field(default=None, repr=False)
    done: bool = False
    items: list[Item] = field(default_factory=list)


@dataclass
class Procedure:
    """Method-of-Procedure unit: procedure -> steps -> items."""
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
    steps: list[Step] = field(default_factory=list)
    current_step: int = 0
    # Downstream ground truth (silver labels): propositions this
    # procedure's SATISFIED probe retroactively proves — e.g. a
    # sha-verified transfer proves the card-quiet claim that gated it.
    resolves: list[str] = field(default_factory=list)

    def items_depth(self) -> int:
        return sum(len(s.items) for s in self.steps)


AgendaEntry = Procedure  # transitional alias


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
    for attempt in range(3):
        fs = dt.SmSysex(transport)
        t0 = time.time()
        try:
            fs._ensure_session()
            fs._rpc("dir", {"dir": {"path": "/", "offset": 0, "lines": 1}},
                    timeout=6.0)
        except dt.DelugeFsError:
            # Measurement: no reply. Theory: WEAK — today a firmware
            # dispatch guard produced this exact signature with no
            # sample involvement at all.
            return UNVERIFIED, "card busy — no fs reply", [
                ("sample-song-loaded", 0.55)]
        elapsed = time.time() - t0
        if elapsed < 0.010:
            # A straggler: the late reply of an earlier timed-out request
            # wearing the same seq. Never believed (the CardModel
            # implausible-shrink rule) — let the backlog drain, then
            # measure again with a fresh round-trip.
            time.sleep(2.0)
            continue
        if elapsed < 1.5:
            return SATISFIED, f"card quiet — fs op in {elapsed:.2f}s", [
                ("sample-song-loaded", 0.15)]
        # Measurement: slow but answering. Theory: stronger — deferral
        # scales with card pressure, and samples are its main source.
        return UNVERIFIED, f"card sluggish ({elapsed:.1f}s)", [
            ("sample-song-loaded", 0.7)]
    return UNVERIFIED, ("straggler replies on every attempt — smsysex "
                        "backlog, timing unmeasurable")


def _sneakernet_copy_instructions() -> list[Item]:
    """Ferry instructions carry the file's ABSOLUTE path — how the
    operator reaches the dev box (scp, mounts, whatever) is their
    business, and scratch may live anywhere (a /raid spool, say)."""
    scratch = Path(__file__).resolve().parents[3] / "build" / "scratch" / "SONG1012.XML"
    return [
        Item("instruction", str(scratch)),
        Item("instruction", "copy SONG1012.XML into SD:/SONGS/"),
        Item("instruction",
             "iPadOS has no eject: let the Files copy fully settle, then "
             "wait a few seconds more — the size probe is the arbiter, "
             "and loading an unverified copy can freeze the device (E102)"),
        Item("instruction",
             "sha256 f330795530022153858c4f899c1c015b98effc72e5de984c3c"
             "8d780477f45069 · 185225 bytes"),
    ]


# FatFS error codes that mean "no card in the slot" vs "no such file".
_FR_CARD_OUT = (1, 3, 11, 13)   # DISK_ERR, NOT_READY, NOT_ENABLED, NO_FILESYSTEM
_FR_NO_FILE = (4, 5, 6)         # NO_FILE, NO_PATH, INVALID_NAME


def _probe_sneakernet(transport: dt.DelugeTransport, proc: "Procedure",
                      device_path: str, want_size: int):
    """Stage detector for the human ferry. An SD swap never crosses the
    7-seg, so the probe — not the DisplayWatcher — advances the cursor,
    deriving the stage from one cheap fs open:

      not-ready error (fast!)  -> card is OUT: eject observed
      no-file error            -> card in, file absent
      clean open, right size   -> ferry complete

    With the card out the dispatcher has no SD work to defer behind, so
    errors return FAST — absence of card is the quickest answer the
    device ever gives."""
    if dt.find_deluge_card() is None:
        # The operator's ritual powers the device down before ejecting —
        # USB vanishing IS the ferry beginning (crisper than any fs error).
        for i in range(1):
            if not proc.steps[i].done:
                proc.steps[i].done = True
                proc.steps[i].items.append(Item(
                    "observation", "USB gone — Deluge powered down"))
        proc.current_step = max(proc.current_step, 1)
        return PENDING, ("Deluge is powered down — copy the file, "
                         "reinsert, power up, probe again"), []
    fs = dt.SmSysex(transport)
    t0 = time.time()
    try:
        fs._ensure_session()
        reply, _ = fs._rpc("open", {"open": {"path": device_path, "write": 0}},
                           timeout=10.0)
    except dt.DelugeFsError:
        return PENDING, ("no fs reply — stage unknown "
                         "(transport trouble, not ferry evidence)"), []
    elapsed = time.time() - t0
    body = reply.get("^open", {})
    err, fid, size = body.get("err", 0), body.get("fid"), body.get("size", 0)
    if err == 0 and fid is not None:
        try:
            fs._rpc("close", {"close": {"fid": fid}}, timeout=8.0)
        except dt.DelugeFsError:
            pass    # fid slot leaks until reboot; noted, not fatal

    def advance(idx: int, note: str) -> None:
        for i in range(idx):
            if not proc.steps[i].done:
                proc.steps[i].done = True
        proc.current_step = idx
        proc.steps[min(idx, len(proc.steps) - 1)].items.append(
            Item("observation", note))

    if err in _FR_CARD_OUT:
        advance(1, f"fs not-ready in {elapsed:.1f}s — card is out")
        return PENDING, (f"card is out (err {err} in {elapsed:.1f}s) — "
                         "copy the file, reinsert, probe again"), []
    if err in _FR_NO_FILE:
        if proc.steps[0].done:
            proc.steps[2].done = False
            proc.current_step = 1
            return PENDING, ("card is back but SONG1012.XML absent — "
                             "copy didn't land; re-ferry"), [
                ("copy-missed", 0.7)]
        return PENDING, ("file not on card yet — begin: eject the SD"), []
    if err == 0:
        if size == want_size:
            for s in proc.steps:
                s.done = True
            proc.current_step = len(proc.steps)
            return SATISFIED, (f"SONG1012.XML on card at {size}B — ferry "
                               f"complete (open in {elapsed:.1f}s)"), [
                ("file-intact", 0.8)]
        return UNVERIFIED, (f"file present but {size}B != {want_size}B — "
                            "partial copy?"), [("file-intact", 0.1)]
    return PENDING, f"unexpected fs err {err} — stage unclear", []


@dataclass
class Cargo:
    """One ferried artifact: identity, both endpoints, and its truth."""
    name: str
    scratch: str
    device_path: str
    sha256: str
    size: int


_CAMPAIGN_FILE = Path(__file__).resolve().parents[3] / "build" / "state" / "campaign.json"


def load_campaign() -> tuple[list[Cargo], dict]:
    """The campaign manifest is the single source of truth — names,
    paths, shas, tokens all derive from it. No sed-edited source."""
    try:
        spec = json.loads(_CAMPAIGN_FILE.read_text())
    except (OSError, ValueError):
        return [], {}
    return [Cargo(**c) for c in spec.get("cargo", [])], spec


def _probe_sneakernet_multi(transport: dt.DelugeTransport, proc: "Procedure",
                            cargo: list[Cargo], shared_fs=None):
    """Stage detector across the WHOLE cargo set: every file must be
    present at size before the ferry completes."""
    if dt.find_deluge_card() is None:
        if not proc.steps[0].done:
            proc.steps[0].done = True
            proc.steps[0].items.append(Item(
                "observation", "USB gone — Deluge powered down"))
        proc.current_step = max(proc.current_step, 1)
        return PENDING, ("Deluge is powered down — copy the cargo, "
                         "reinsert, power up, probe again"), []
    fs = shared_fs if shared_fs is not None else dt.SmSysex(transport)
    t0 = time.time()
    present, missing, wrong = [], [], []
    for c in cargo:
        try:
            fs._ensure_session()
            reply, _ = fs._rpc("open", {"open": {"path": c.device_path,
                                                 "write": 0}}, timeout=10.0)
        except dt.DelugeFsError:
            return PENDING, ("no fs reply — stage unknown "
                            "(transport trouble, not ferry evidence)"), []
        body = reply.get("^open", {})
        err, fid, size = body.get("err", 0), body.get("fid"), body.get("size", 0)
        if err == 0 and fid is not None:
            try:
                fs._rpc("close", {"close": {"fid": fid}}, timeout=8.0)
            except dt.DelugeFsError:
                pass
        if err in _FR_CARD_OUT:
            if not proc.steps[0].done:
                proc.steps[0].done = True
                proc.steps[0].items.append(Item(
                    "observation", f"fs not-ready — card is out"))
            proc.current_step = max(proc.current_step, 1)
            return PENDING, (f"card is out (err {err}) — copy the cargo, "
                             "reinsert, probe again"), []
        if err in _FR_NO_FILE:
            missing.append(c.name)
        elif err == 0 and size == c.size:
            present.append(f"{c.name}✓{size}B")
        elif err == 0:
            wrong.append(f"{c.name} {size}B≠{c.size}B")
        else:
            return PENDING, f"unexpected fs err {err} on {c.name}", []
    elapsed = time.time() - t0
    if wrong:
        return UNVERIFIED, ("size mismatch: " + ", ".join(wrong)
                            + (f" · ok: {', '.join(present)}" if present else "")), [
            ("file-intact", 0.1)]
    if missing:
        if proc.steps[0].done:
            proc.steps[2].done = False
            proc.current_step = 1
            return PENDING, (f"card is back but missing: {', '.join(missing)}"
                             f" ({len(present)}/{len(cargo)} aboard)"), [
                ("copy-missed", 0.7)]
        return PENDING, (f"{len(missing)}/{len(cargo)} not on card yet — "
                         "begin: power down and eject"), []
    for s in proc.steps:
        s.done = True
    proc.current_step = len(proc.steps)
    return SATISFIED, (f"all {len(cargo)} files at size "
                       f"({'; '.join(present)}) in {elapsed:.1f}s"), [
        ("file-intact", 0.8)]


def _probe_transfer_multi(transport: dt.DelugeTransport, cargo: list[Cargo],
                          screen=None, shared_fs=None):
    """Sha read-back over EVERY cargo file — one mismatch blocks all.
    The screen poller PAUSES for the duration: its steady small
    transactions can hold the TX ring under the stream pump's headroom
    gate (the servicer fs paths always paused; probes must too)."""
    import hashlib
    fs = shared_fs if shared_fs is not None else dt.SmSysex(transport)
    oks, fails = [], []
    if screen is not None:
        screen.pause()
    try:
        return _transfer_multi_inner(fs, cargo)
    finally:
        if screen is not None:
            screen.resume()


def _transfer_multi_inner(fs, cargo: list[Cargo]):
    import hashlib
    oks, fails = [], []
    for i, c in enumerate(cargo):
        if i:
            # Empirical: the second of back-to-back readAll streams
            # stalls (isolated 2026-08-10; singles flow in ~3s). A
            # settle between streams restores flow — the sequencing
            # defect is on the fix list; this honors the finding.
            time.sleep(3.0)
        scratch = Path(c.scratch)
        if not scratch.is_file():
            return UNVERIFIED, f"nothing staged at {c.scratch}", []
        want = hashlib.sha256(scratch.read_bytes()).hexdigest()
        data = None
        for attempt in range(3):
            try:
                data = fs.read_all(c.device_path, first_timeout=60.0,
                                   block_timeout=15.0)
                break
            except dt.DelugeFsError:
                # Consecutive-readAll dispatch suppression (isolated
                # 2026-08-10): the request after a completed stream can
                # vanish undispatched. The window clears with time —
                # wait it out and re-request rather than giving up.
                time.sleep(20.0)
        if data is None:
            return UNVERIFIED, (f"readAll did not flow for {c.name} "
                                "after 3 patient attempts"), [
                ("file-intact", 0.5)]
        got = hashlib.sha256(data).hexdigest()
        if got == want:
            oks.append(f"{c.name}✓")
        else:
            fails.append(f"{c.name} {got[:8]}≠{want[:8]}")
    if fails:
        return UNVERIFIED, (f"sha mismatch: {', '.join(fails)}"
                            f" · ok: {', '.join(oks) or '—'}"), [
            ("file-intact", 0.05)]
    return SATISFIED, (f"sha verified — all {len(cargo)} files "
                       f"({', '.join(oks)})"), [("file-intact", 0.98)]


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
        data = fs.read_all(device_path, first_timeout=45.0, block_timeout=15.0)
    except dt.DelugeFsError as err:
        # Measurement: the stream didn't flow. That says NOTHING about
        # the copy itself — the pump defers behind SD pressure (boot
        # sample loads starve it entirely). file-intact stays vacuous.
        return UNVERIFIED, f"readAll stream did not flow ({err})", [
            ("file-intact", 0.5), ("sample-song-loaded", 0.75)]
    got = hashlib.sha256(data).hexdigest()
    if got == want:
        return SATISFIED, (f"sha verified on device ({len(data)} bytes) — "
                           "scratch promoted to current"), [
            ("file-intact", 0.98)]
    return UNVERIFIED, (f"sha mismatch: device {got[:12]} vs scratch "
                        f"{want[:12]}"), [("file-intact", 0.05)]


def _probe_display_shows(transport: dt.DelugeTransport, token: str,
                         seconds: float = 4.0,
                         alternates: tuple[str, ...] = ()) -> tuple[str, str]:
    """Wire-telemetry probe: read the 7-seg over sysex and look for
    `token` in the (possibly scrolling) text."""
    from synth.engine.sevenseg import decode_window
    seen: list[str] = []
    deadline = time.time() + seconds
    while time.time() < deadline:
        frame = transport.seven_seg()
        if frame:
            window = decode_window(frame).strip()
            if window and (not seen or seen[-1] != window):
                seen.append(window)
            wanted = (token, *alternates)
            hit = next((tk for tk in wanted for w in (window, *seen[-6:])
                        if w and (w in tk or tk in w)), None)
            if hit:
                return SATISFIED, (f"display evidence {hit!r} for {wanted} "
                                   f"(windows {seen[-4:]})")
        time.sleep(0.2)
    return UNVERIFIED, (f"none of {(token, *alternates)} seen — display read "
                        f"{seen[-6:] or 'nothing'}")


def _probe_hear_fused(transport: dt.DelugeTransport,
                      observer: "RoomObserver | None", ledger,
                      watcher_tail, groove_path: str, bpm: float,
                      token: str = "", label: str = "the-song"):
    """Close the perceptual loop: fuse WIRE telemetry (display state
    carried over sysex — protocol evidence, not vision) with AUDIO
    (room capture) against the groove's expected qualities, via
    calibration-discounted Dempster combination. Neither modality alone
    may satisfy this — belief must survive combination, and conflict is
    surfaced, not renormalized away.

    Modality namespace: wire:* (protocol telemetry) · audio:* (room
    capture) · vision:* (reserved — the iPad camera lands here as a
    third mass assignment with its own ledger-earned α)."""
    from synth.engine import belief as bel
    frame = ("performing", "silent-loaded", "wrong-audio")

    # WIRE: two instruments — the display tail names WHAT is resident,
    # and the MIDI clock witnesses THAT the transport rolls. Clock at the
    # composed tempo commits wire mass to the performing singleton: the
    # wire can testify through a quiet passage where the ear goes dim.
    tail = watcher_tail() if watcher_tail else ""
    wanted_tokens = ("KIT0", "IT01", "T016") + ((token,) if token else ())
    wire_saw = [tk for tk in wanted_tokens if tk in tail]
    heard_wire = transport.send_and_listen(b"", cable=0, listen_s=2.5)
    ticks = heard_wire.count(0xF8)
    clock_bpm = ticks / 2.5 * 60 / 24 if ticks else 0.0
    expected_wire = {bpm, round(bpm * 1.5), round(bpm / 2)}
    if ticks >= 20 and any(abs(clock_bpm - e) <= 4 for e in expected_wire):
        m_wire = {frozenset(("performing",)): 0.7, frozenset(frame): 0.3}
        wire_note = (f"wire: clock ROLLING {clock_bpm:.1f} BPM "
                     f"({ticks} ticks/2.5s), tail {wire_saw or '—'}")
    elif ticks >= 20:
        m_wire = {frozenset(("performing",)): 0.55, frozenset(frame): 0.45}
        wire_note = (f"wire: clock rolling at ODD {clock_bpm:.1f} BPM, "
                     f"tail {wire_saw or '—'}")
    elif wire_saw:
        m_wire = {frozenset(("performing", "silent-loaded")): 0.65,
                  frozenset(frame): 0.35}
        wire_note = f"wire: clock silent; {wire_saw} in display tail"
    else:
        m_wire = bel.vacuous(frame)
        wire_note = "wire: clock silent, no display evidence"
    a_wire, wire_alpha = ledger.discount_alpha("wire:display", 0)
    m_wire = bel.discount(m_wire, a_wire, frame)

    # AUDIO: tempo + onset density vs the groove's expectations.
    expected = {bpm, round(bpm * 1.5), round(bpm / 2)}
    if observer is None or not observer.status()["active"]:
        m_audio = bel.vacuous(frame)
        audio_note = "audio: no mic attached (vacuous)"
    else:
        s = observer.status()
        heard = s["estimated_bpm"]
        tempo_hit = heard and any(abs(heard - e) <= 3 for e in expected)
        rhythmic = s["onsets_per_minute"] >= 60
        if tempo_hit:
            # A tempo estimate within ±3 of expectation is self-validating
            # evidence — autocorrelation cannot conjure 117.9 from silence.
            # Level thresholds don't get a veto (they once classified a
            # quietly-monitored performance as silent-loaded).
            m_audio = {frozenset(("performing",)): 0.75,
                       frozenset(frame): 0.25}
        elif rhythmic:
            m_audio = {frozenset(("performing", "wrong-audio")): 0.5,
                       frozenset(frame): 0.5}
        elif s["onsets_per_minute"] < 30 and s["rms"] < 0.005:
            m_audio = {frozenset(("silent-loaded",)): 0.6,
                       frozenset(frame): 0.4}
        else:
            m_audio = {frozenset(frame): 1.0}
        audio_note = (f"audio: {heard or '—'} BPM (want {sorted(expected)}), "
                     f"{s['onsets_per_minute']}/min onsets, rms {s['rms']}")
    a_audio, audio_alpha = ledger.discount_alpha("audio:room", 0)
    m_audio = bel.discount(m_audio, a_audio, frame)

    # Each modality's claim is ITS OWN ledgered forecast (pignistic p),
    # so resolutions score wire and audio separately and each earns its
    # discount α — the mechanism by which the fusion strengthens.
    def pignistic(m, h):
        return sum(v / len(f) for f, v in m.items() if h in f)
    for obs, m in (("wire:display", m_wire), ("audio:room", m_audio)):
        ledger.record(observer=obs, proposition="song1012-performing",
                      verdict="modality",
                      evidence=f"pignistic from {len(m)} focal sets",
                      procedure="hear-the-song",
                      p=round(pignistic(m, "performing"), 3))

    combined, conflict = bel.combine(m_wire, m_audio)
    b = bel.belief(combined, "performing")
    evidence = (f"fused Bel(performing)={b:.2f} K={conflict:.2f} · "
                f"{wire_note} [{wire_alpha}] · {audio_note} [{audio_alpha}]")
    theories = [(f"{label}-performing", round(min(0.95, max(0.05, b)), 2))]
    if conflict > 0.4:
        return UNVERIFIED, f"senses disagree — {evidence}", theories
    if b >= 0.5:
        return SATISFIED, evidence, theories
    return UNVERIFIED, evidence, theories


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
        self._ledger = ObservationLedger()
        self._transport = transport
        self._firmware: str | None = None    # lazily read; reset on restart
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
                steps=[
                    Step("Press [LOAD] — the song browser opens",
                         done_when=lambda s, tail: s.startswith("static:")
                         and any(c.isdigit() for c in s[7:])),
                    Step("Turn (SELECT) until the display reads 1001",
                         done_when=lambda s, tail: "1001" in tail),
                    Step("Press (SELECT) to load SONG1001",
                         done_when=lambda s, tail: s == "marquee"
                         or s.startswith("static:1001")),
                ],
            ),
        ]
        self.items.extend(self._campaign_procedures(transport, observer))
        # card-quiet is unreachable while the default preset is the
        # sample-backed Boards; parked behind the ceremony until the
        # streaming-write firmware makes USB transfers worth gating.
        self.items.append(self.items.pop(
            next(i for i, it in enumerate(self.items) if it.id == "card-quiet")))
        self._restore()

    def _campaign_procedures(self, transport, observer) -> list["AgendaEntry"]:
        """Instantiate ferry → verify → load → hear from the cargo
        manifest. Every name, path, sha, and display token derives from
        the manifest — one source of truth, N files, zero sed."""
        cargo, spec = load_campaign()
        if not cargo:
            return []
        target = spec.get("load_target") or cargo[-1].name
        token = "".join(ch for ch in target if ch.isdigit())[-4:] or target[:4]
        cid = spec.get("id") or target.lower()
        bpm = float(spec.get("bpm", 116.0))
        groove = spec.get("groove", "")
        many = len(cargo) > 1
        what = f"{len(cargo)} files" if many else cargo[0].name

        copy_items = [Item("instruction", str(Path(c.scratch).resolve()))
                      for c in cargo]
        copy_items.append(Item("instruction",
            f"copy {'these files' if many else 'it'} into SD:/SONGS/"))
        copy_items.append(Item("instruction",
            "iPadOS has no eject: let the Files copy fully settle, then "
            "wait a few seconds more — size and sha probes arbitrate "
            "before anything loads (a truncated copy freezes: E102)"))
        copy_items += [Item("instruction",
                            f"{c.name}: sha256 {c.sha256} · {c.size} bytes")
                       for c in cargo]

        ferry = AgendaEntry(
            id=f"ferry-{cid}",
            title=f"Sneakernet xfer ({what} ride the SD)",
            detail=("USB writes crawl until the streaming-write firmware "
                    "lands; cargo rides the card. The probe derives the "
                    "stage from fs evidence per file."),
            kind="manual", target=[],
            steps=[
                Step("Power down the Deluge and eject the SD"),
                Step(f"Copy {what} into /SONGS/ on the card",
                     items=copy_items),
                Step("Reinsert the SD and power the Deluge back up"),
            ],
        )
        ferry.probe = lambda: _probe_sneakernet_multi(
            transport, ferry, cargo, getattr(self, "fs", None))

        verify = AgendaEntry(
            id=f"verify-{cid}",
            title=f"Verify {what} on card (sha read-back, every file)",
            detail=("Streams each cargo file back over USB and "
                    "sha-compares against scratch. ALL digests must "
                    "match; one mismatch blocks the load."),
            kind="auto", target=[],
            probe=lambda: _probe_transfer_multi(
                transport, cargo, getattr(self, "screen", None),
                getattr(self, "fs", None)),
            resolves=[f"ferry-{cid}", "file-intact"],
        )

        load = AgendaEntry(
            id=f"load-{cid}",
            title=f"Load {target} on the device",
            detail=(f"Wait for Verify ✓ FIRST (E102 risk). Then LOAD, "
                    f"browse to {target}; wire telemetry must show "
                    f"{token}."),
            kind="manual", target=[],
            probe=lambda: _probe_display_shows(
                transport, token, alternates=("KIT016",)),
            steps=[
                Step("Press [LOAD] — the song browser opens",
                     done_when=lambda s, tail: s.startswith("static:")
                     and any(ch.isdigit() for ch in s[7:])),
                Step(f"Turn (SELECT) until the display reads {token}",
                     done_when=lambda s, tail, tk=token: tk in tail),
                Step(f"Press (SELECT) to load {target}",
                     done_when=lambda s, tail, tk=token: s == "marquee"
                     or s.startswith(f"static:{tk}")),
                Step("Press [LOAD] to launch the armed song "
                     "(load+back flash while armed)"),
            ],
        )

        hear = AgendaEntry(
            id="hear-the-song",
            title=f"Press play — the Deluge performs {target}",
            detail=("Playback verification by fusion: wire (clock rate, "
                    "display tail) x audio (tempo, onset density) vs the "
                    "groove's expectations; Bel(performing) > 0.5 after "
                    "per-modality discount (alpha from the ledger)."),
            kind="approval", target=[],
            probe=lambda: _probe_hear_fused(
                transport, observer, self._ledger,
                getattr(self, "watcher_tail", None), groove, bpm,
                token=token, label=target.lower()),
            resolves=[f"load-{cid}"],
        )
        return [ferry, verify, load, hear]

    def _restore(self) -> None:
        try:
            saved = json.loads(_STATE_FILE.read_text())
        except (OSError, ValueError):
            return
        for item in self.items:
            if state := saved.get(item.id):
                item.state = state.get("state", item.state)
                item.evidence = state.get("evidence", item.evidence)
                item.current_step = state.get("current_step", 0)
                for step, sstate in zip(item.steps, state.get("steps", [])):
                    step.done = sstate.get("done", False)
                    step.items = [Item(x["kind"], x["content"])
                                  for x in sstate.get("items", [])]

    def _persist(self) -> None:
        _STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        _STATE_FILE.write_text(json.dumps(
            {i.id: {"state": i.state, "evidence": i.evidence,
                    "current_step": i.current_step,
                    "steps": [{"done": s.done,
                               "items": [{"kind": it.kind, "content": it.content}
                                          for it in s.items]}
                              for s in i.steps]}
             for i in self.items},
            indent=2,
        ))

    def get(self, item_id: str) -> AgendaEntry | None:
        return next((i for i in self.items if i.id == item_id), None)

    @property
    def current(self) -> str:
        return next((i.id for i in self.items
                     if i.state not in (SATISFIED, PARKED)), "")

    async def on_display(self, state: str, tail: str) -> None:
        """DisplayWatcher hook — the FSM advance. For a focal procedure
        WITH steps: check the current step's display predicate; when it
        fires, record the observation as an item, advance the cursor,
        and when the last step lands auto-run the procedure's probe.
        For step-less procedures, the legacy watch predicate applies."""
        import asyncio
        import time as _time
        proc = self.get(self.current)
        if proc is None:
            return
        if proc.steps and proc.current_step < len(proc.steps):
            step = proc.steps[proc.current_step]
            try:
                if step.done_when is None or not step.done_when(state, tail):
                    return
            except Exception:
                return
            step.done = True
            step.items.append(Item(
                "observation", f"display {state} · tail …{tail[-40:]}"))
            self._ledger.record(
                observer="watch:display", proposition=f"{proc.id}/step{proc.current_step}",
                verdict="satisfied", evidence=f"display {state}",
                procedure=proc.id, step=proc.current_step,
                items_depth=proc.items_depth())
            proc.current_step += 1
            self._persist()
            if proc.current_step >= len(proc.steps) and proc.probe is not None:
                await asyncio.to_thread(self.probe, proc.id)
            return
        if proc.watch is None or proc.probe is None:
            return
        try:
            if not proc.watch(state, tail):
                return
        except Exception:
            return
        now = _time.monotonic()
        if now - getattr(self, "_last_auto", 0.0) < 10.0:
            return
        self._last_auto = now
        await asyncio.to_thread(self.probe, proc.id)

    def probe(self, item_id: str) -> AgendaEntry | None:
        item = self.get(item_id)
        if item is None:
            return None
        if item.probe is not None:
            t0 = time.time()
            result = item.probe()
            theories = []
            if len(result) == 3:
                item.state, item.evidence, theories = result
            else:
                item.state, item.evidence = result
            elapsed_ms = (time.time() - t0) * 1000.0
            depth = item.items_depth()
            # Every probe verdict is a forecast — ledger it with its FSM
            # context so the observer earns a state-aware track record.
            verdict = ("vacuous" if "unmeasurable" in item.evidence
                       else item.state)
            if self._firmware is None:
                # Epoch axis: a reflash must start a fresh track record.
                self._firmware = self._transport.identity() or "unknown"
            self._ledger.record(
                observer=f"probe:{item.id}", proposition=item.id,
                verdict=verdict, evidence=item.evidence,
                procedure=item.id, step=item.current_step,
                items_depth=depth, elapsed_ms=elapsed_ms,
                firmware=self._firmware)
            for proposition, confidence in theories:
                # Pattern activations (RETE reading): a claim matched a
                # known heuristic pattern; the activation is ledgered
                # apart from the measurement and surfaced wearing its
                # live state-aware record, so a habitually-wrong pattern
                # discounts itself before conclusions lock.
                observer = f"activation:{item.id}"
                brier, n = self._ledger.score(observer, depth)
                track = (f"Brier {brier:.2f}/n={n}" if brier is not None
                         else "uncalibrated")
                item.evidence += (f" · activation {proposition} "
                                  f"p={confidence:.2f} [{track}]")
                self._ledger.record(
                    observer=observer, proposition=proposition,
                    verdict="activation", evidence=item.evidence,
                    procedure=item.id, step=item.current_step,
                    items_depth=depth, p=confidence,
                    firmware=self._firmware)
            if item.state != SATISFIED:
                if salt := self._ledger.salt(f"probe:{item.id}", depth):
                    item.evidence += f" · {salt}"
            elif item.resolves:
                for proposition in item.resolves:
                    n = self._ledger.resolve(
                        proposition, True, f"downstream:{item.id}")
                    if n:
                        log.info("calibration: %s resolved %d '%s' claims true",
                                 item.id, n, proposition)
            self._persist()
        return item

    def confirm(self, item_id: str, satisfied: bool) -> AgendaEntry | None:
        item = self.get(item_id)
        if item is None:
            return None
        item.state = SATISFIED if satisfied else PENDING
        if satisfied and not item.evidence:
            item.evidence = "human attestation"
        # A human confirm is gold-label ground truth for every open claim
        # observers made about this proposition.
        n = self._ledger.resolve(item_id, satisfied, "human-confirm")
        if n:
            log.info("calibration: human confirm resolved %d '%s' claims %s",
                     n, item_id, satisfied)
        self._persist()
        return item
