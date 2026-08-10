"""The engine's ear: rolling room-audio analysis.

Browser mic → PCM16 mono → RoomObserver. Analysis runs on every feed
with numpy/scipy (devenv/uv):

  time domain  — RMS, peak, crest, zero-crossing rate
  STFT         — Hann, 512, hop 128 (scipy.signal.stft)
  spectral     — centroid, rolloff, bandwidth, flatness, dominant
  mel          — 40-band mel energies (normalized)
  flux         — half-wave spectral flux → onsets + tempo
  bands        — sub / bass / low-mid / mid / high / air
  HPSS         — median-filter harmonic/percussive (Fitzgerald)
  chroma       — 12 pitch-class energies from STFT peaks
  voice-ish    — bass-band / hat-band onset rates

WAV snapshots: build/observe/latest.wav every few seconds.
"""
from __future__ import annotations

import threading
import time
import wave
from pathlib import Path

import numpy as np
from scipy.ndimage import median_filter

WINDOW_SECONDS = 30.0
N_FFT = 512
HOP = 128
ONSET_REFRACTORY = 0.08
FLUX_RATIO = 1.75
SNAPSHOT_EVERY = 5.0
BPM_LOW, BPM_HIGH = 60.0, 200.0
MAG_HIST = 64          # STFT frames for HPSS (~0.5 s @ hop 128 / 16 kHz)
N_MELS = 40
CHROMA_BINS = 12

BANDS = (
    ("sub", 20.0, 80.0),
    ("bass", 80.0, 250.0),
    ("lowmid", 250.0, 500.0),
    ("mid", 500.0, 2000.0),
    ("high", 2000.0, 5000.0),
    ("air", 5000.0, 8000.0),
)

_SNAPSHOT_DIR = Path(__file__).resolve().parents[3] / "build" / "observe"


def _hz_to_mel(f: np.ndarray | float) -> np.ndarray | float:
    return 2595.0 * np.log10(1.0 + np.asarray(f) / 700.0)


def _mel_to_hz(m: np.ndarray | float) -> np.ndarray | float:
    return 700.0 * (10.0 ** (np.asarray(m) / 2595.0) - 1.0)


def _mel_filterbank(n_fft: int, rate: int, n_mels: int = N_MELS) -> np.ndarray:
    """Triangular mel filterbank (n_mels, n_fft//2+1)."""
    n_bins = n_fft // 2 + 1
    f_max = rate / 2.0
    mels = np.linspace(_hz_to_mel(0.0), _hz_to_mel(f_max), n_mels + 2)
    hz = _mel_to_hz(mels)
    bins = np.floor((n_fft + 1) * hz / rate).astype(int)
    bins = np.clip(bins, 0, n_bins - 1)
    fb = np.zeros((n_mels, n_bins), dtype=np.float64)
    for i in range(n_mels):
        left, center, right = bins[i], bins[i + 1], bins[i + 2]
        if center == left:
            center += 1
        if right == center:
            right += 1
        right = min(right, n_bins - 1)
        for j in range(left, center):
            fb[i, j] = (j - left) / max(1, center - left)
        for j in range(center, right):
            fb[i, j] = (right - j) / max(1, right - center)
    # L1 normalize each filter
    s = fb.sum(axis=1, keepdims=True)
    s[s == 0] = 1.0
    return fb / s


def _band_mask(freqs: np.ndarray, lo: float, hi: float) -> np.ndarray:
    return (freqs >= lo) & (freqs < hi)


class RoomObserver:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._rate = 16000
        self._samples = np.zeros(0, dtype=np.float32)
        self._total = 0
        self._last_feed = 0.0
        self._pending = np.zeros(0, dtype=np.float32)
        self._energies: list[tuple[float, float]] = []
        self._fluxes: list[tuple[float, float]] = []
        self._onsets: list[float] = []
        self._band_onsets: dict[str, list[float]] = {"bass": [], "high": []}
        self._prev_band: dict[str, float] = {"bass": 0.0, "high": 0.0}
        self._prev_mag: np.ndarray | None = None
        self._mag_hist: list[np.ndarray] = []
        self._last_features: dict = {}
        self._last_snapshot = 0.0
        self._mel_fb: np.ndarray | None = None
        self._mel_rate = 0

    def _ensure_mel(self, rate: int) -> np.ndarray:
        if self._mel_fb is None or self._mel_rate != rate:
            self._mel_fb = _mel_filterbank(N_FFT, rate, N_MELS)
            self._mel_rate = rate
        return self._mel_fb

    # -- ingest ------------------------------------------------------

    def feed(self, pcm16: bytes, sample_rate: int) -> int:
        if len(pcm16) < 2:
            return 0
        raw = np.frombuffer(pcm16, dtype="<i2")
        chunk = raw.astype(np.float32) / 32768.0
        now = time.monotonic()
        with self._lock:
            self._rate = sample_rate or self._rate
            self._samples = np.concatenate([self._samples, chunk])
            self._total += len(chunk)
            self._last_feed = now
            keep = int(WINDOW_SECONDS * self._rate)
            if len(self._samples) > keep:
                self._samples = self._samples[-keep:]
            self._pending = np.concatenate([self._pending, chunk])
            self._analyze_pending(now)
            if now - self._last_snapshot >= SNAPSHOT_EVERY:
                self._last_snapshot = now
                self._write_snapshot()
        return len(chunk)

    def _analyze_pending(self, now: float) -> None:
        rate = self._rate
        # Sliding window: each step consumes HOP samples, analyses last N_FFT.
        while len(self._pending) >= N_FFT:
            frame = self._pending[:N_FFT]
            self._pending = self._pending[HOP:]

            # time domain on the newest hop inside the frame
            hop = frame[-HOP:]
            rms = float(np.sqrt(np.mean(hop ** 2)))
            peak = float(np.max(np.abs(hop)))
            crest = (peak / rms) if rms > 1e-6 else 0.0
            zcr = float(np.mean(np.abs(np.diff(np.signbit(hop).astype(np.int8)))))

            # Single-frame rFFT (equivalent to one STFT column)
            windowed = frame * np.hanning(N_FFT).astype(np.float32)
            spec = np.fft.rfft(windowed)
            mag = np.abs(spec)
            freqs = np.fft.rfftfreq(N_FFT, d=1.0 / rate)
            power = mag ** 2
            psum = float(power.sum()) or 1e-20

            # shape
            centroid = float((freqs * power).sum() / psum)
            bandwidth = float(np.sqrt(((freqs - centroid) ** 2 * power).sum() / psum))
            cump = np.cumsum(power)
            rolloff = float(freqs[min(int(np.searchsorted(cump, 0.85 * psum)), len(freqs) - 1)])
            body = mag[1:]
            body = np.maximum(body, 1e-20)
            flatness = float(np.exp(np.mean(np.log(body))) / np.mean(body))
            dom_k = int(np.argmax(mag[1:]) + 1)
            dominant = float(freqs[dom_k])

            # bands
            bands: dict[str, float] = {}
            for name, lo, hi in BANDS:
                m = _band_mask(freqs, lo, hi)
                bands[name] = float(power[m].sum() / psum)

            # mel
            fb = self._ensure_mel(rate)
            mel = fb @ power
            mel_n = mel / (mel.sum() or 1e-20)

            # chroma from power
            chroma = np.zeros(CHROMA_BINS, dtype=np.float64)
            for k, f in enumerate(freqs):
                if k == 0 or f < 40.0 or f > 5000.0:
                    continue
                midi = 69.0 + 12.0 * np.log2(f / 440.0)
                pc = int(round(midi)) % 12
                chroma[pc] += power[k]
            chroma = chroma / (chroma.sum() or 1e-20)

            # spectral flux
            flux = 0.0
            if self._prev_mag is not None and len(self._prev_mag) == len(mag):
                diff = mag - self._prev_mag
                flux = float(np.sum(diff[diff > 0]) / (mag.sum() + 1e-9))
            self._prev_mag = mag

            self._energies.append((now, rms))
            self._fluxes.append((now, flux))
            max_e = int(WINDOW_SECONDS * rate / HOP)
            if len(self._energies) > max_e:
                self._energies = self._energies[-max_e:]
            if len(self._fluxes) > max_e:
                self._fluxes = self._fluxes[-max_e:]

            # global onset
            recent_flux = [f for _, f in self._fluxes[-48:]]
            if len(recent_flux) >= 12:
                floor = float(np.median(recent_flux))
                if (flux > max(0.015, floor * FLUX_RATIO)
                        and (not self._onsets
                             or now - self._onsets[-1] > ONSET_REFRACTORY)):
                    self._onsets.append(now)
                    if len(self._onsets) > 400:
                        self._onsets = self._onsets[-400:]

            # band onsets
            self._band_onset(now, "bass", bands["bass"] + bands["sub"], 0.10)
            self._band_onset(now, "high", bands["high"] + bands["air"], 0.08)

            # HPSS on recent magnitude history
            self._mag_hist.append(mag)
            if len(self._mag_hist) > MAG_HIST:
                self._mag_hist = self._mag_hist[-MAG_HIST:]
            harm_r, perc_r = self._hpss_ratio()

            self._last_features = {
                "rms": rms,
                "peak": peak,
                "crest": crest,
                "zcr": zcr,
                "flux": flux,
                "centroid_hz": centroid,
                "bandwidth_hz": bandwidth,
                "rolloff_hz": rolloff,
                "flatness": flatness,
                "dominant_hz": dominant,
                "band_sub": bands["sub"],
                "band_bass": bands["bass"],
                "band_lowmid": bands["lowmid"],
                "band_mid": bands["mid"],
                "band_high": bands["high"],
                "band_air": bands["air"],
                "harmonic_ratio": harm_r,
                "percussive_ratio": perc_r,
                "chroma": chroma.tolist(),
                "mel": mel_n.tolist(),
            }

    def _band_onset(self, now: float, name: str, energy: float,
                    floor: float) -> None:
        prev = self._prev_band.get(name, 0.0)
        self._prev_band[name] = energy
        hist = self._band_onsets[name]
        if energy > max(floor, prev * 1.65):
            if not hist or now - hist[-1] > ONSET_REFRACTORY:
                hist.append(now)
                if len(hist) > 200:
                    del hist[:-200]

    def _hpss_ratio(self) -> tuple[float, float]:
        """Fitzgerald-style median-filter HPSS on recent STFT frames."""
        if len(self._mag_hist) < 7:
            return 0.5, 0.5
        S = np.stack(self._mag_hist, axis=1)  # (freq, time)
        # harmonic: median across time; percussive: median across frequency
        harm = median_filter(S, size=(1, 7))
        perc = median_filter(S, size=(17, 1))
        # soft mask on latest frame
        h = harm[:, -1]
        p = perc[:, -1]
        mask_h = h ** 2 / (h ** 2 + p ** 2 + 1e-20)
        mag2 = S[:, -1] ** 2
        harm_e = float((mask_h * mag2).sum())
        perc_e = float(((1.0 - mask_h) * mag2).sum())
        total = harm_e + perc_e or 1e-20
        return harm_e / total, perc_e / total

    # -- features ----------------------------------------------------

    def _estimate_bpm(self, now: float) -> float:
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
            bin_id = int(round(np.log(bpm) / 0.03))
            votes[bin_id] = votes.get(bin_id, 0) + 1
        if not votes:
            return 0.0
        best, count = max(votes.items(), key=lambda kv: kv[1])
        if count < 4:
            return 0.0
        return round(float(np.exp(best * 0.03)), 1)

    def _opm(self, times: list[float], now: float, window: float = 12.0) -> float:
        recent = [t for t in times if now - t <= window]
        return round(len(recent) * (60.0 / window), 1)

    def status(self) -> dict:
        now = time.monotonic()
        with self._lock:
            age = now - self._last_feed if self._last_feed else float("inf")
            second = [e for t, e in self._energies if now - t <= 1.0]
            rms = float(np.sqrt(np.mean(np.square(second)))) if second else 0.0
            peak = float(max(second)) if second else 0.0
            feat = dict(self._last_features)
            chroma = feat.pop("chroma", [0.0] * CHROMA_BINS)
            feat.pop("mel", None)  # reserved for richer clients; not in proto yet
            return {
                "active": age < 3.0,
                "rms": round(rms, 4),
                "peak": round(peak, 4),
                "onsets_per_minute": self._opm(self._onsets, now),
                "estimated_bpm": self._estimate_bpm(now),
                "seconds_buffered": round(len(self._samples) / self._rate, 1),
                "last_chunk_age": (round(age, 1) if age != float("inf")
                                   else -1.0),
                "spectral_centroid_hz": round(feat.get("centroid_hz", 0.0), 1),
                "spectral_rolloff_hz": round(feat.get("rolloff_hz", 0.0), 1),
                "spectral_bandwidth_hz": round(feat.get("bandwidth_hz", 0.0), 1),
                "spectral_flatness": round(feat.get("flatness", 0.0), 4),
                "dominant_hz": round(feat.get("dominant_hz", 0.0), 1),
                "zcr": round(feat.get("zcr", 0.0), 4),
                "crest": round(feat.get("crest", 0.0), 3),
                "flux": round(feat.get("flux", 0.0), 4),
                "band_sub": round(feat.get("band_sub", 0.0), 4),
                "band_bass": round(feat.get("band_bass", 0.0), 4),
                "band_lowmid": round(feat.get("band_lowmid", 0.0), 4),
                "band_mid": round(feat.get("band_mid", 0.0), 4),
                "band_high": round(feat.get("band_high", 0.0), 4),
                "band_air": round(feat.get("band_air", 0.0), 4),
                "harmonic_ratio": round(feat.get("harmonic_ratio", 0.5), 3),
                "percussive_ratio": round(feat.get("percussive_ratio", 0.5), 3),
                "bass_onsets_per_minute": self._opm(
                    self._band_onsets["bass"], now),
                "hat_onsets_per_minute": self._opm(
                    self._band_onsets["high"], now),
                "chroma": [round(float(c), 4) for c in chroma],
            }

    def mel_spectrum(self) -> list[float]:
        """Latest 40-band mel energies (normalized), empty if cold."""
        with self._lock:
            return list(self._last_features.get("mel", []))

    # -- snapshot ----------------------------------------------------

    def _write_snapshot(self) -> None:
        _SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
        tmp = _SNAPSHOT_DIR / "latest.wav.tmp"
        pcm = np.clip(self._samples * 32767.0, -32768, 32767).astype("<i2")
        with wave.open(str(tmp), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(self._rate)
            w.writeframes(pcm.tobytes())
        tmp.replace(_SNAPSHOT_DIR / "latest.wav")
