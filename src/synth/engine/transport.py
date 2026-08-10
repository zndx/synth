"""ALSA rawmidi transport for the Deluge.

Talks straight to /dev/snd/midiC<card>D0 with the prefer-subdevice ioctl
to select the USB-MIDI cable (subdevice 2 = "upstream USB port 3", the
firmware's SysEx cable). Each transaction opens a fresh fd — cheap, and
it guarantees no stale buffered input from earlier traffic (the device
chats RPN/MPE config on boot).

Protocol facts are firmware-derived (components/oss-deluge @ pinned sha):
  identity  F0 7E 7F 06 01 F7  -> ...version triple at bytes 12-14
  ping      F0 00 21 7B 01 00 F7 -> F0 00 21 7B 01 7F ...
  7-seg     F0 00 21 7B 01 02 01 00 F7
            -> F0 00 21 7B 01 02 41 00 00 <5 packed> F7
  packing   pack_8bit_to_7bit: byte 0 carries the MSBs (the dots),
            bytes 1..4 the low 7 bits of each digit.
"""
from __future__ import annotations

import contextlib
import fcntl
import os
import queue
import select
import struct
import threading
import time
from pathlib import Path

SNDRV_CTL_IOCTL_RAWMIDI_PREFER_SUBDEVICE = 0x40045532  # _IOW('U', 0x32, int)

SYSEX_CABLE = 2  # subdevice index for "upstream USB port 3 (sysex)"

IDENTITY_REQUEST = bytes.fromhex("F07E7F0601F7")
IDENTITY_REPLY_PREFIX = bytes.fromhex("F07E7F0602")
PING_REQUEST = bytes.fromhex("F000217B0100F7")
PING_REPLY_PREFIX = bytes.fromhex("F000217B017F")
SEVENSEG_REQUEST = bytes.fromhex("F000217B01020100F7")
SEVENSEG_REPLY_PREFIX = bytes.fromhex("F000217B010241")


def find_deluge_card() -> int | None:
    try:
        text = Path("/proc/asound/cards").read_text()
    except OSError:
        return None
    for line in text.splitlines():
        if "[Deluge" in line:
            return int(line.split("[", 1)[0].strip())
    return None


def midi_cable_count(card: int) -> int:
    """Count output substreams — 1 on pre-community firmware, 3 on current."""
    try:
        text = Path(f"/proc/asound/card{card}/midi0").read_text()
    except OSError:
        return 0
    return sum(1 for line in text.splitlines() if line.startswith("Output "))


def unpack_7seg(packed: bytes) -> list[int]:
    """packed[0] carries the MSBs (dots); packed[1..4] the low 7 bits."""
    return [packed[1 + i] | (((packed[0] >> i) & 1) << 7) for i in range(4)]


def parse_identity(reply: bytes) -> str | None:
    idx = reply.find(IDENTITY_REPLY_PREFIX)
    if idx < 0 or len(reply) < idx + 15:
        return None
    major, minor, patch = reply[idx + 12 : idx + 15]
    return f"{major}.{minor}.{patch}"


def parse_7seg(reply: bytes) -> list[int] | None:
    idx = reply.find(SEVENSEG_REPLY_PREFIX)
    if idx < 0:
        return None
    packed = reply[idx + 9 : idx + 14]  # 9-byte header, then 5 packed bytes
    if len(packed) < 5:
        return None
    return unpack_7seg(packed)


# Pattern events on the engine's own tick grid (24 PPQN, 96 ticks per
# 4/4 bar): (tick_in_loop, note, velocity, duration_ticks, channel).
# Kit rows sit at 36+ (MIDI Follow root); 60+ reaches melodic clips.
PatternEvents = list[tuple[int, int, int, int, int]]

# One-bar demo pattern, channel 0 (MIDI Follow ch A).
DEMO_PATTERN: PatternEvents = [
    (0, 36, 110, 10, 0), (24, 36, 96, 10, 0), (48, 36, 110, 10, 0), (72, 36, 96, 10, 0),
    (12, 38, 70, 6, 0), (36, 38, 70, 6, 0), (60, 38, 70, 6, 0), (84, 38, 84, 6, 0),
    (0, 60, 80, 20, 0), (24, 63, 80, 20, 0), (48, 67, 80, 20, 0), (72, 70, 80, 44, 0),
]


class ClockLeader:
    """MIDI clock leader: Start, then drift-corrected 0xF8 ticks at
    24 PPQN until stopped (the follower advances only on our ticks).
    Optionally sequences a pattern on the same tick grid — the engine
    as timekeeper AND player."""

    def __init__(self, cable: int = 0) -> None:
        self._cable = cable
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._pattern: PatternEvents = []
        self._bar_ticks = 96

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self, bpm: float, pattern: PatternEvents | None = None,
              bar_ticks: int = 96) -> bool:
        self.stop()
        card = find_deluge_card()
        if card is None:
            return False
        self._pattern = pattern or []
        self._bar_ticks = max(1, bar_ticks)
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run, args=(card, bpm), daemon=True
        )
        self._thread.start()
        return True

    def stop(self) -> None:
        if self._thread is not None:
            self._stop.set()
            self._thread.join(timeout=2)
            self._thread = None

    def _run(self, card: int, bpm: float) -> None:
        interval = 60.0 / (bpm * 24.0)  # 24 PPQN
        ctl = os.open(f"/dev/snd/controlC{card}", os.O_RDWR)
        try:
            fcntl.ioctl(ctl, SNDRV_CTL_IOCTL_RAWMIDI_PREFER_SUBDEVICE,
                        struct.pack("i", self._cable))
            fd = os.open(f"/dev/snd/midiC{card}D0", os.O_WRONLY)
        finally:
            os.close(ctl)
        channels = {ch for *_, ch in self._pattern} or {0}
        try:
            # Flush before starting: an unclean predecessor (engine kill
            # mid-roll) may have left notes sounding — the drone bug.
            for ch in channels:
                os.write(fd, bytes([0xB0 | ch, 123, 0]))  # all notes off
                os.write(fd, bytes([0xB0 | ch, 120, 0]))  # all sound off
            os.write(fd, bytes([0xFA]))
            next_tick = time.monotonic()
            tick = 0
            pending_offs: list[tuple[int, int, int]] = []  # (off_tick, note, channel)
            while not self._stop.is_set():
                os.write(fd, bytes([0xF8]))
                bar_tick = tick % self._bar_ticks
                for on_tick, note, velocity, duration, channel in self._pattern:
                    if bar_tick == on_tick:
                        os.write(fd, bytes([0x90 | channel, note, velocity]))
                        pending_offs.append((tick + duration, note, channel))
                if pending_offs:
                    due = [(n, c) for t, n, c in pending_offs if t <= tick]
                    if due:
                        for note, channel in due:
                            os.write(fd, bytes([0x90 | channel, note, 0]))
                        pending_offs = [(t, n, c) for t, n, c in pending_offs if t > tick]
                tick += 1
                next_tick += interval
                delay = next_tick - time.monotonic()
                if delay > 0:
                    time.sleep(delay)
            for _, note, channel in pending_offs:
                os.write(fd, bytes([0x90 | channel, note, 0]))
            for ch in channels:
                os.write(fd, bytes([0xB0 | ch, 123, 0]))
            os.write(fd, bytes([0xFC]))
        except OSError:
            pass
        finally:
            os.close(fd)


def _open_cable(card: int, cable: int) -> int:
    ctl = os.open(f"/dev/snd/controlC{card}", os.O_RDWR)
    try:
        fcntl.ioctl(ctl, SNDRV_CTL_IOCTL_RAWMIDI_PREFER_SUBDEVICE,
                    struct.pack("i", cable))
        return os.open(f"/dev/snd/midiC{card}D0", os.O_RDWR | os.O_NONBLOCK)
    finally:
        os.close(ctl)


def _extract_frames(buf: bytearray) -> list[bytes]:
    """Pull complete F0..F7 sysex frames from an accumulating buffer,
    leaving any trailing partial frame in place."""
    frames: list[bytes] = []
    while True:
        start = buf.find(0xF0)
        if start < 0:
            buf.clear()  # non-sysex noise between frames — drop
            break
        end = buf.find(0xF7, start)
        if end < 0:
            del buf[:start]  # hold the partial frame for the next read
            break
        frames.append(bytes(buf[start:end + 1]))
        del buf[:end + 1]
    return frames


class SysexChannel:
    """One persistent fd on the SysEx cable, one reader thread.

    The fresh-fd-per-transaction model lost async smsysex replies: the
    firmware answers seconds later (deferred behind SD/audio work), by
    which point our fd was closed or a competing poll had opened another.
    Here a single long-lived reader continuously drains the cable and
    routes each complete frame to whichever pending request matches it —
    so a slow reply is never lost, and screen polls and fs ops interleave
    without racing. Waiters match on the whole frame (seq for JSON,
    prefix for identity/ping/7-seg)."""

    def __init__(self, cable: int = SYSEX_CABLE) -> None:
        self._cable = cable
        self._fd: int | None = None
        self._write_lock = threading.Lock()
        self._waiters: dict[int, tuple] = {}   # id -> (match_fn, Queue)
        self._waiters_lock = threading.Lock()
        self._next_id = 0
        self._reader: threading.Thread | None = None
        self._stop = threading.Event()

    def _ensure_open(self) -> bool:
        if self._fd is not None:
            return True
        card = find_deluge_card()
        if card is None:
            return False
        try:
            self._fd = _open_cable(card, self._cable)
        except OSError:
            self._fd = None
            return False
        self._stop.clear()
        self._reader = threading.Thread(target=self._read_loop, daemon=True)
        self._reader.start()
        return True

    def _read_loop(self) -> None:
        buf = bytearray()
        fd = self._fd
        assert fd is not None
        while not self._stop.is_set():
            try:
                r, _, _ = select.select([fd], [], [], 0.1)
                if not r:
                    continue
                chunk = os.read(fd, 4096)
            except (BlockingIOError, InterruptedError):
                continue
            except OSError:
                break  # device detached — drop the fd, reopen on next use
            buf += chunk
            for frame in _extract_frames(buf):
                self._route(frame)
        with contextlib.suppress(OSError):
            if fd is not None:
                os.close(fd)
        self._fd = None

    def _route(self, frame: bytes) -> None:
        with self._waiters_lock:
            for key, (match, q, sticky) in list(self._waiters.items()):
                if match(frame):
                    with contextlib.suppress(Exception):
                        q.put_nowait(frame)
                    if not sticky:
                        del self._waiters[key]
                    return
        # No waiter. Unsolicited JSON (e.g. the ^saved push) is worth a log
        # line; display frames and other chatter stay silent.
        if (frame.startswith(SYSEX_DELUGE_HDR) and len(frame) > 7
                and frame[5] in JSON_REPLY_COMMANDS):
            import logging
            logging.getLogger("synth.engine").info(
                "unsolicited sysex JSON: %s",
                frame[7:frame.rfind(0xF7)][:120].decode("ascii", "replace"))

    def subscribe(self, match):
        """Sticky waiter: every matching frame lands on the queue until
        cancelled. For multi-frame exchanges (streaming bulk reads)."""
        q: queue.Queue = queue.Queue(maxsize=64)
        with self._waiters_lock:
            key = self._next_id
            self._next_id += 1
            self._waiters[key] = (match, q, True)

        def cancel() -> None:
            with self._waiters_lock:
                self._waiters.pop(key, None)
        return q, cancel

    def request(self, payload: bytes, match, timeout: float) -> bytes | None:
        """Write payload, wait for the first frame satisfying match(frame)."""
        if not self._ensure_open():
            return None
        q: queue.Queue = queue.Queue(maxsize=1)
        with self._waiters_lock:
            key = self._next_id
            self._next_id += 1
            self._waiters[key] = (match, q, False)
        try:
            with self._write_lock:
                if self._fd is None:
                    return None
                os.write(self._fd, payload)
            return q.get(timeout=timeout)
        except (OSError, queue.Empty):
            return None
        finally:
            with self._waiters_lock:
                self._waiters.pop(key, None)

    def write(self, payload: bytes) -> bool:
        if not self._ensure_open():
            return False
        try:
            with self._write_lock:
                if self._fd is None:
                    return False
                os.write(self._fd, payload)
            return True
        except OSError:
            return False


class DelugeTransport:
    """SysEx-cable I/O via one persistent reader (SysexChannel);
    realtime notes/clock use their own cable-0 fds elsewhere."""

    def __init__(self, cable: int = SYSEX_CABLE) -> None:
        self._cable = cable
        self._lock = threading.Lock()
        self._channel = SysexChannel(cable)

    def transact(self, request: bytes, reply_prefix: bytes,
                 timeout: float = 2.0, complete=None) -> bytes | None:
        """One request/reply on the SysEx cable. `complete(frame)->bool`
        matches a single complete frame (smsysex replies amid other
        traffic); otherwise match on reply_prefix."""
        if complete is not None:
            match = complete
        else:
            def match(frame: bytes) -> bool:
                return frame.startswith(reply_prefix)
        return self._channel.request(request, match, timeout)

    def send(self, data: bytes, cable: int | None = None) -> bool:
        """Fire-and-forget raw MIDI bytes. Cable-2 (SysEx, HID) rides the
        persistent channel; other cables (realtime notes) get a quick
        fresh fd — they're write-only, no reply to lose."""
        target = self._cable if cable is None else cable
        if target == self._cable:
            return self._channel.write(data)
        card = find_deluge_card()
        if card is None:
            return False
        with self._lock:
            try:
                fd = _open_cable(card, target)
            except OSError:
                return False
            try:
                os.write(fd, data)
                return True
            finally:
                os.close(fd)

    def popup(self) -> bool:
        """Firmware's canned hello popup (scrolls on the 7-seg)."""
        return self.send(bytes.fromhex("F000217B0101F7"))

    def send_and_listen(self, request: bytes, cable: int, listen_s: float) -> bytes:
        """Write, then collect whatever the device sends back on the same
        cable for a window — probe primitive (e.g. clock ticks after 0xFA).
        Uses a dedicated fresh fd (cable 0 realtime; distinct from the
        persistent SysEx reader)."""
        card = find_deluge_card()
        if card is None:
            return b""
        with self._lock:
            try:
                fd = _open_cable(card, cable)
            except OSError:
                return b""
            try:
                os.write(fd, request)
                heard = bytearray()
                deadline = time.monotonic() + listen_s
                while time.monotonic() < deadline:
                    r, _, _ = select.select([fd], [], [], 0.05)
                    if r:
                        try:
                            heard += os.read(fd, 4096)
                        except BlockingIOError:
                            continue
                return bytes(heard)
            finally:
                os.close(fd)

    def identity(self) -> str | None:
        reply = self.transact(IDENTITY_REQUEST, IDENTITY_REPLY_PREFIX)
        return parse_identity(reply) if reply else None

    def ping(self) -> bool:
        return self.transact(PING_REQUEST, PING_REPLY_PREFIX) is not None

    def seven_seg(self) -> list[int] | None:
        reply = self.transact(SEVENSEG_REQUEST, SEVENSEG_REPLY_PREFIX)
        return parse_7seg(reply) if reply else None


# ─── smsysex: JSON filesystem RPC over the SysEx cable ───────────────
# Protocol (firmware storage/smsysex.cpp @ our build):
#   request: F0 00 21 7B 01 04 <seq> <ascii json> [00 <packed>] F7
#   reply:   F0 00 21 7B 01 05 <seq> <ascii json> [00 <packed>] F7
# seq = (sid << 3) | msgid; a "session" op grants sid and the seq range.
# Binary blocks pack 7 data bytes into 8 wire bytes (leading high-bits
# byte). Constraints: 1024-byte blocks, 25 dir entries/page, 4 handles.

import json as _json

SYSEX_JSON_HDR = bytes([0xF0, 0x00, 0x21, 0x7B, 0x01, 0x04])
SYSEX_DELUGE_HDR = bytes([0xF0, 0x00, 0x21, 0x7B, 0x01])
# Replies arrive as command 5 (JsonReply, seq echoed) OR command 4 with
# seq 0 — the firmware's "device-initiated" path, used e.g. for session
# grants (smsysex.cpp startDirect vs startReply).
JSON_REPLY_COMMANDS = (0x04, 0x05)
# 1024-byte payloads need firmware incomingSysexBuffer ≥2048
# (rch/smsysex-diag). Stock community is 1024 and silently drops
# full-block writes (~1220 B frames).
FS_BLOCK = 1024
# Doc says 25 entries/page. Empirically (2026-08-08, v1.3.0-dev build)
# the ceiling is on reply BYTES, not entries: /SONGS answers at 5 lines
# and goes silent at 6, while short-named root listed 20 fine. Start
# small; dir() halves further on silence.
FS_DIR_PAGE = 5
FATFS_ERRORS = {
    0: "OK", 1: "disk error", 2: "internal error", 3: "drive not ready",
    4: "file not found", 5: "path not found", 6: "invalid path name",
    7: "access denied or directory full", 8: "already exists",
    9: "invalid file/dir object", 10: "write protected", 11: "invalid drive",
    12: "volume not mounted", 13: "no FAT filesystem", 14: "mkfs aborted",
    15: "timeout", 16: "file locked", 17: "out of memory",
    18: "too many open files", 19: "invalid parameter",
}


class DelugeFsError(RuntimeError):
    def __init__(self, op: str, err: int | None = None, detail: str = ""):
        self.err = err
        reason = detail or (FATFS_ERRORS.get(err, f"error {err}") if err is not None
                            else "no reply (device detached or SysEx busy)")
        super().__init__(f"smsysex {op}: {reason}")


def pack_7bit(data: bytes) -> bytes:
    out = bytearray()
    for i in range(0, len(data), 7):
        group = data[i:i + 7]
        hi = 0
        body = bytearray()
        for j, b in enumerate(group):
            if b & 0x80:
                hi |= 1 << j
            body.append(b & 0x7F)
        out.append(hi)
        out += body
    return bytes(out)


def unpack_7bit(wire: bytes) -> bytes:
    out = bytearray()
    for i in range(0, len(wire), 8):
        group = wire[i:i + 8]
        if not group:
            break
        hi = group[0]
        for j, b in enumerate(group[1:]):
            out.append(b | 0x80 if hi & (1 << j) else b)
    return bytes(out)


class SmSysex:
    """One JSON-RPC conversation with the device's filesystem service.

    Serialized by DelugeTransport's lock underneath; sessions are cheap
    and re-established lazily after any framing failure.
    """

    def __init__(self, transport: DelugeTransport) -> None:
        self._transport = transport
        self._seq_range: tuple[int, int] = (1, 7)   # pre-session: sid 0
        self._seq_next = 1
        self._session = False

    def _take_seq(self) -> int:
        lo, hi = self._seq_range
        seq = self._seq_next
        self._seq_next = lo if seq >= hi else seq + 1
        return seq

    @staticmethod
    def _reply_body(frame: bytes, seq: int, allow_zero: bool = False) -> bytes | None:
        """If a single complete sysex frame is the JSON reply for `seq`,
        return its payload (after cmd+seq, up to F7); else None. The seq
        must match — late replies routed by the persistent reader carry
        their own seq, so a straggler from a prior op can't be mistaken
        for this one. Seq 0 (device-initiated) is accepted ONLY for the
        session handshake (allow_zero) — honoring it for every op let any
        pushed JSON instantly satisfy any pending rpc, which once graded
        a dead card as 'quiet in 0.00s'. Diagnostic ^stage frames don't
        count."""
        if not frame.startswith(SYSEX_DELUGE_HDR) or len(frame) < 8:
            return None
        ok = (seq,) if not allow_zero else (seq, 0)
        if frame[5] not in JSON_REPLY_COMMANDS or frame[6] not in ok:
            return None
        end = frame.rfind(0xF7)
        body = frame[len(SYSEX_DELUGE_HDR) + 2:end if end >= 0 else len(frame)]
        if body.lstrip()[:9] == b'{"^stage"':
            return None
        return body

    def _rpc(self, op: str, obj: dict, payload: bytes | None = None,
             timeout: float = 6.0) -> tuple[dict, bytes]:
        # Generous default: the firmware defers smsysex behind SD/audio
        # work (handleNextSysEx bails while currentlyAccessingCard).
        # A device REBOOT invalidates our session and the firmware drops
        # unknown-session messages silently — so every non-session op
        # re-handshakes lazily whenever the session flag has dropped.
        if op != "session":
            self._ensure_session()
        body = _json.dumps(obj, separators=(",", ":")).encode("ascii")
        frame = None
        for attempt in range(3):
            # Every op here is idempotent and the seq matcher discards
            # stale late replies, so retrying through the device's
            # latency spikes is safe. Fresh seq per attempt.
            seq = self._take_seq()
            msg = SYSEX_JSON_HDR + bytes([seq]) + body
            if payload is not None:
                msg += b"\x00" + pack_7bit(payload)
            msg += b"\xF7"
            zero_ok = op == "session"
            raw = self._transport.transact(
                msg, SYSEX_DELUGE_HDR, timeout,
                complete=lambda fr, s=seq, z=zero_ok:
                    self._reply_body(fr, s, allow_zero=z) is not None)
            if raw is not None:
                frame = self._reply_body(raw, seq, allow_zero=zero_ok)
                if frame is not None:
                    break
        if frame is None:
            self._session = False
            raise DelugeFsError(op)
        sep = frame.find(0)
        json_part = frame[:sep] if sep >= 0 else frame
        data = unpack_7bit(frame[sep + 1:]) if sep >= 0 else b""
        try:
            reply = _json.loads(json_part.decode("ascii"))
        except ValueError as exc:
            raise DelugeFsError(op, detail=f"unparseable reply: {exc}") from exc
        return reply, data

    def _ensure_session(self) -> None:
        if self._session:
            return
        reply, _ = self._rpc("session", {"session": {"tag": "synth"}})
        body = reply.get("^session")
        if not isinstance(body, dict):
            # Whatever answered, it was not a session grant — treating it
            # as one would run every later op on a phantom session.
            raise DelugeFsError("session",
                                detail=f"no ^session grant in reply: {reply}")
        lo = body.get("midMin")
        hi = body.get("midMax")
        if isinstance(lo, int) and isinstance(hi, int) and 0 < lo <= hi <= 0x7F:
            self._seq_range = (lo, hi)
            self._seq_next = lo
        self._session = True

    @staticmethod
    def _check(op: str, body: dict) -> dict:
        err = body.get("err", 0)
        if err:
            raise DelugeFsError(op, err)
        return body

    def dir(self, path: str) -> list[dict]:
        entries: list[dict] = []
        offset = 0
        lines = FS_DIR_PAGE
        while True:
            try:
                reply, _ = self._rpc("dir", {"dir": {
                    "path": path or "/", "offset": offset, "lines": lines}})
            except DelugeFsError:
                if lines > 1:
                    lines = max(1, lines // 2)  # long names → smaller pages
                    continue  # _rpc re-handshakes the dropped session
                raise
            body = self._check("dir", reply.get("^dir", {}))
            page = body.get("list", [])
            entries.extend(page)
            if len(page) < lines:
                return entries
            offset += len(page)

    def read_file(self, path: str):
        """Yield the file's bytes in device-sized blocks."""
        self._ensure_session()
        reply, _ = self._rpc("open", {"open": {"path": path, "write": 0}})
        body = self._check("open", reply.get("^open", {}))
        fid, size = body["fid"], body.get("size", 0)
        try:
            addr = 0
            while addr < size:
                want = min(FS_BLOCK, size - addr)
                reply, data = {}, b""
                for attempt in range(4):
                    try:
                        reply, data = self._rpc("read", {"read": {
                            "fid": fid, "addr": addr, "size": want}}, timeout=6.0)
                        break
                    except DelugeFsError:
                        # Latency spike — the seq matcher discards the
                        # late reply as stale, so a clean retry is safe.
                        if attempt == 3:
                            raise
                        self._session = True  # session is fine; op lagged
                rbody = self._check("read", reply.get("^read", {}))
                got = rbody.get("size", len(data))
                if got == 0:
                    break
                yield data[:got]
                addr += got
        finally:
            self._rpc("close", {"close": {"fid": fid}})

    def read_all(self, path: str, first_timeout: float = 8.0,
                 block_timeout: float = 4.0) -> bytes:
        """Streaming bulk read (rch/streaming firmware): one readAll
        request, then the device pumps ^blk frames back-to-back. Falls
        back is the CALLER's job (DelugeFsError on old firmware)."""
        self._ensure_session()
        seq = self._take_seq()
        body = _json.dumps({"readAll": {"path": path}},
                           separators=(",", ":")).encode("ascii")
        msg = SYSEX_JSON_HDR + bytes([seq]) + body + b"\xF7"

        def match(frame: bytes) -> bool:
            if not frame.startswith(SYSEX_DELUGE_HDR) or len(frame) < 8:
                return False
            return frame[5] in JSON_REPLY_COMMANDS and frame[6] in (seq, 0)

        channel = self._transport._channel
        q, cancel = channel.subscribe(match)
        try:
            if not channel.write(msg):
                raise DelugeFsError("readAll")
            chunks: dict[int, bytes] = {}
            size = None
            deadline = time.monotonic() + first_timeout
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise DelugeFsError(
                        "readAll", detail="stream stalled "
                        f"({sum(map(len, chunks.values()))}/{size} bytes)")
                try:
                    frame = q.get(timeout=min(remaining, block_timeout))
                except Exception:
                    continue
                end = frame.rfind(0xF7)
                payload = frame[len(SYSEX_DELUGE_HDR) + 2:end]
                sep = payload.find(0)
                json_part = payload[:sep] if sep >= 0 else payload
                data = unpack_7bit(payload[sep + 1:]) if sep >= 0 else b""
                try:
                    reply = _json.loads(json_part.decode("ascii"))
                except ValueError:
                    continue
                if "^readAll" in reply:
                    ack = reply["^readAll"]
                    if ack.get("err"):
                        raise DelugeFsError("readAll", ack["err"])
                    size = ack.get("size", 0)
                    if size == 0:
                        return b""
                    deadline = time.monotonic() + block_timeout * 4
                    continue
                blk = reply.get("^blk")
                if blk is None:
                    continue
                if blk.get("err"):
                    raise DelugeFsError("readAll", blk["err"])
                got = blk.get("size", len(data))
                if got:
                    chunks[blk.get("addr", 0)] = data[:got]
                deadline = time.monotonic() + block_timeout * 4
                if blk.get("done"):
                    out = b"".join(chunks[a] for a in sorted(chunks))
                    if size is not None and len(out) != size:
                        raise DelugeFsError(
                            "readAll", detail=f"assembled {len(out)} != {size}")
                    return out
        finally:
            cancel()

    def write_file(self, path: str, chunks) -> int:
        self._ensure_session()
        reply, _ = self._rpc("open", {"open": {"path": path, "write": 1}})
        body = self._check("open", reply.get("^open", {}))
        fid = body["fid"]
        written = 0
        try:
            buffer = bytearray()
            done = False
            chunk_iter = iter(chunks)
            while not done:
                while len(buffer) < FS_BLOCK and not done:
                    try:
                        buffer += next(chunk_iter)
                    except StopIteration:
                        done = True
                block = bytes(buffer[:FS_BLOCK])
                del buffer[:FS_BLOCK]
                if not block:
                    break
                reply, _ = self._rpc("write", {"write": {
                    "fid": fid, "addr": written, "size": len(block)}},
                    payload=block, timeout=5.0)
                self._check("write", reply.get("^write", {}))
                written += len(block)
        finally:
            self._rpc("close", {"close": {"fid": fid}})
        return written

    def op(self, name: str, args: dict) -> None:
        self._ensure_session()
        reply, _ = self._rpc(name, {name: args})
        self._check(name, reply.get(f"^{name}", {}))
