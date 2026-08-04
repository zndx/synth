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

import fcntl
import os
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


# One-bar demo pattern on the engine's own tick grid (24 PPQN, 96-tick
# bar): (tick_in_bar, note, velocity, duration_ticks) on channel 1.
# Kit rows sit at 36+ (MIDI Follow root); 60+ reaches melodic clips.
DEMO_PATTERN: list[tuple[int, int, int, int]] = [
    (0, 36, 110, 10), (24, 36, 96, 10), (48, 36, 110, 10), (72, 36, 96, 10),
    (12, 38, 70, 6), (36, 38, 70, 6), (60, 38, 70, 6), (84, 38, 84, 6),
    (0, 60, 80, 20), (24, 63, 80, 20), (48, 67, 80, 20), (72, 70, 80, 44),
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
        self._pattern: list[tuple[int, int, int, int]] = []

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self, bpm: float, pattern: list[tuple[int, int, int, int]] | None = None) -> bool:
        self.stop()
        card = find_deluge_card()
        if card is None:
            return False
        self._pattern = pattern or []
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
        try:
            os.write(fd, bytes([0xFA]))
            next_tick = time.monotonic()
            tick = 0
            pending_offs: list[tuple[int, int]] = []  # (off_tick, note)
            while not self._stop.is_set():
                os.write(fd, bytes([0xF8]))
                bar_tick = tick % 96
                for on_tick, note, velocity, duration in self._pattern:
                    if bar_tick == on_tick:
                        os.write(fd, bytes([0x90, note, velocity]))
                        pending_offs.append((tick + duration, note))
                if pending_offs:
                    due = [n for t, n in pending_offs if t <= tick]
                    if due:
                        for note in due:
                            os.write(fd, bytes([0x90, note, 0]))
                        pending_offs = [(t, n) for t, n in pending_offs if t > tick]
                tick += 1
                next_tick += interval
                delay = next_tick - time.monotonic()
                if delay > 0:
                    time.sleep(delay)
            for _, note in pending_offs:
                os.write(fd, bytes([0x90, note, 0]))
            os.write(fd, bytes([0xFC]))
        except OSError:
            pass
        finally:
            os.close(fd)


class DelugeTransport:
    """One transaction = open cable, drain, write, collect reply, close."""

    def __init__(self, cable: int = SYSEX_CABLE) -> None:
        self._cable = cable
        self._lock = threading.Lock()

    def _open(self, card: int) -> int:
        ctl = os.open(f"/dev/snd/controlC{card}", os.O_RDWR)
        try:
            fcntl.ioctl(ctl, SNDRV_CTL_IOCTL_RAWMIDI_PREFER_SUBDEVICE,
                        struct.pack("i", self._cable))
            return os.open(f"/dev/snd/midiC{card}D0", os.O_RDWR | os.O_NONBLOCK)
        finally:
            os.close(ctl)

    def transact(self, request: bytes, reply_prefix: bytes,
                 timeout: float = 2.0) -> bytes | None:
        card = find_deluge_card()
        if card is None:
            return None
        with self._lock:
            try:
                fd = self._open(card)
            except OSError:
                return None
            try:
                os.write(fd, request)
                reply = bytearray()
                deadline = time.monotonic() + timeout
                while time.monotonic() < deadline:
                    r, _, _ = select.select([fd], [], [], 0.05)
                    if not r:
                        continue
                    try:
                        reply += os.read(fd, 4096)
                    except BlockingIOError:
                        continue
                    idx = reply.find(reply_prefix)
                    if idx >= 0 and 0xF7 in reply[idx:]:
                        return bytes(reply)
                return None
            finally:
                os.close(fd)

    def send(self, data: bytes, cable: int | None = None) -> bool:
        """Fire-and-forget raw MIDI bytes on a cable (default: the SysEx
        cable; realtime/notes go to cable index 0 = 'USB port 1')."""
        card = find_deluge_card()
        if card is None:
            return False
        original = self._cable
        with self._lock:
            try:
                if cable is not None:
                    self._cable = cable
                fd = self._open(card)
            except OSError:
                return False
            finally:
                self._cable = original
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
        cable for a window — probe primitive (e.g. clock ticks after 0xFA)."""
        card = find_deluge_card()
        if card is None:
            return b""
        original = self._cable
        with self._lock:
            try:
                self._cable = cable
                fd = self._open(card)
            except OSError:
                return b""
            finally:
                self._cable = original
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
