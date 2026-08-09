"""The engine's ear: rolling room-audio analysis.

A browser mic streams PCM16 mono through the gateway; RoomObserver keeps
a rolling window and derives features cheaply enough for a shared host
(pure stdlib — block RMS, energy-flux onsets, inter-onset tempo vote).
Every few seconds the current window lands at build/observe/latest.wav
for deeper offline analysis.

The tempo estimate is the observation loop's capstone: the sequencer
says 116 BPM, the air should agree.
"""
from __future__ import annotations

import array
import math
import threading
import time
import wave
from pathlib import Path

WINDOW_SECONDS = 30.0
BLOCK = 512                    # analysis block (32 ms @ 16 kHz)
ONSET_REFRACTORY = 0.10        # s — one onset per drum hit, not per cycle
ONSET_RATIO = 1.6              # block energy vs local median → onset
SNAPSHOT_EVERY = 5.0           # s between WAV snapshots
BPM_LOW, BPM_HIGH = 60.0, 200.0

_SNAPSHOT_DIR = Path(__file__).resolve().parents[3] / "build" / "observe"


class RoomObserver:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._samples = array.array("h")
        self._rate = 16000
        self._total = 0
        self._last_feed = 0.0
        self._pending = array.array("h")   # residue < BLOCK
        self._energies: list[tuple[float, float]] = []  # (t, block RMS 0..1)
        self._onsets: list[float] = []                  # engine-clock seconds
        self._last_snapshot = 0.0

    # -- ingest ------------------------------------------------------

    def feed(self, pcm16: bytes, sample_rate: int) -> int:
        chunk = array.array("h")
        chunk.frombytes(pcm16[: len(pcm16) - (len(pcm16) % 2)])
        now = time.monotonic()
        with self._lock:
            self._rate = sample_rate or self._rate
            self._samples.extend(chunk)
            self._total += len(chunk)
            self._last_feed = now
            keep = int(WINDOW_SECONDS * self._rate)
            if len(self._samples) > keep:
                del self._samples[: len(self._samples) - keep]
            self._pending.extend(chunk)
            self._analyze_pending(now)
            if now - self._last_snapshot >= SNAPSHOT_EVERY:
                self._last_snapshot = now
                self._write_snapshot()
        return len(chunk)

    def _analyze_pending(self, now: float) -> None:
        while len(self._pending) >= BLOCK:
            block = self._pending[:BLOCK]
            del self._pending[:BLOCK]
            acc = 0
            for s in block:
                acc += s * s
            rms = math.sqrt(acc / BLOCK) / 32768.0
            self._energies.append((now, rms))
            if len(self._energies) > int(WINDOW_SECONDS * self._rate / BLOCK):
                self._energies.pop(0)
            recent = [e for _, e in self._energies[-40:]]
            if len(recent) >= 12:
                floor = sorted(recent)[len(recent) // 2]
                if (rms > max(0.01, floor * ONSET_RATIO)
                        and (not self._onsets or now - self._onsets[-1] > ONSET_REFRACTORY)):
                    self._onsets.append(now)
                    if len(self._onsets) > 400:
                        self._onsets.pop(0)

    # -- features ----------------------------------------------------

    def _estimate_bpm(self, now: float) -> float:
        """Dominant inter-onset interval, folded into the BPM band.

        Successive-onset gaps vote in 3% bins; harmonics fold (a half-
        tempo gap counts for its double). Needs a steady 8s of onsets.
        """
        onsets = [t for t in self._onsets if now - t <= 12.0]
        if len(onsets) < 8:
            return 0.0
        votes: dict[int, int] = {}
        for a, b in zip(onsets, onsets[1:]):
            gap = b - a
            if gap <= 0.05:
                continue
            bpm = 60.0 / gap
            while bpm < BPM_LOW:
                bpm *= 2
            while bpm > BPM_HIGH:
                bpm /= 2
            if not BPM_LOW <= bpm <= BPM_HIGH:
                continue
            bin_id = round(math.log(bpm) / 0.03)
            votes[bin_id] = votes.get(bin_id, 0) + 1
        if not votes:
            return 0.0
        best, count = max(votes.items(), key=lambda kv: kv[1])
        if count < 4:
            return 0.0
        return round(math.exp(best * 0.03), 1)

    def status(self) -> dict:
        now = time.monotonic()
        with self._lock:
            age = now - self._last_feed if self._last_feed else float("inf")
            second = [e for t, e in self._energies if now - t <= 1.0]
            rms = math.sqrt(sum(e * e for e in second) / len(second)) if second else 0.0
            peak = max(second) if second else 0.0
            recent_onsets = [t for t in self._onsets if now - t <= 12.0]
            return {
                "active": age < 3.0,
                "rms": round(rms, 4),
                "peak": round(peak, 4),
                "onsets_per_minute": round(len(recent_onsets) * 5.0, 1),
                "estimated_bpm": self._estimate_bpm(now),
                "seconds_buffered": round(len(self._samples) / self._rate, 1),
                "last_chunk_age": round(age, 1) if age != float("inf") else -1.0,
            }

    # -- snapshot ----------------------------------------------------

    def _write_snapshot(self) -> None:
        _SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
        tmp = _SNAPSHOT_DIR / "latest.wav.tmp"
        with wave.open(str(tmp), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(self._rate)
            w.writeframes(self._samples.tobytes())
        tmp.replace(_SNAPSHOT_DIR / "latest.wav")
