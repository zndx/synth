"""The engine's ear: rolling room-audio analysis.

A browser mic streams PCM16 mono through the gateway; RoomObserver keeps
a rolling window and runs a real-time analysis stack on every block:

  time domain  — RMS, peak, crest, zero-crossing rate
  STFT         — Hann-windowed 512-pt real FFT (stdlib, no numpy)
  spectral     — centroid, rolloff, bandwidth, flatness, dominant bin
  flux         — half-wave rectified spectral flux → onsets + tempo
  bands        — sub / bass / low-mid / mid / high / air energy
  HPSS-lite    — median-filter harmonic vs percussive ratio
  chroma       — 12 pitch-class energy (for bass/pad tonality)

Every few seconds the current window lands at build/observe/latest.wav.
The tempo estimate is the observation loop's capstone: the sequencer
says 116 BPM, the air should agree — and the spectrum should show kit
energy in the right bands when three voices are live.
"""
from __future__ import annotations

import array
import math
import threading
import time
import wave
from pathlib import Path

WINDOW_SECONDS = 30.0
BLOCK = 512                     # 32 ms @ 16 kHz — power of two for FFT
HOP = BLOCK                     # non-overlapping for live path (cheap)
ONSET_REFRACTORY = 0.08         # s
FLUX_RATIO = 1.8                # flux vs local median → onset
SNAPSHOT_EVERY = 5.0
BPM_LOW, BPM_HIGH = 60.0, 200.0
SPEC_HISTORY = 48               # frames for HPSS-lite (~1.5 s @ 16 kHz)
CHROMA_BINS = 12

# Band edges in Hz — Nyquist at 16 kHz is 8 kHz, so "air" tops out there.
BANDS = (
    ("sub", 20.0, 80.0),
    ("bass", 80.0, 250.0),
    ("lowmid", 250.0, 500.0),
    ("mid", 500.0, 2000.0),
    ("high", 2000.0, 5000.0),
    ("air", 5000.0, 8000.0),
)

_SNAPSHOT_DIR = Path(__file__).resolve().parents[3] / "build" / "observe"


# ── pure-stdlib real FFT magnitudes ─────────────────────────────────

def _bit_reverse_permute(n: int) -> list[int]:
    bits = n.bit_length() - 1
    return [int(f"{i:0{bits}b}"[::-1], 2) for i in range(n)]


_PERM512 = _bit_reverse_permute(BLOCK)


def _fft_inplace(re: list[float], im: list[float]) -> None:
    """In-place Cooley–Tukey radix-2 FFT. n = len(re) must be power of 2."""
    n = len(re)
    for i, j in enumerate(_PERM512 if n == BLOCK else _bit_reverse_permute(n)):
        if j > i:
            re[i], re[j] = re[j], re[i]
            im[i], im[j] = im[j], im[i]
    length = 2
    while length <= n:
        half = length // 2
        ang = -2.0 * math.pi / length
        w_re, w_im = math.cos(ang), math.sin(ang)
        for start in range(0, n, length):
            wr, wi = 1.0, 0.0
            for k in range(half):
                i = start + k
                j = i + half
                tr = wr * re[j] - wi * im[j]
                ti = wr * im[j] + wi * re[j]
                re[j] = re[i] - tr
                im[j] = im[i] - ti
                re[i] += tr
                im[i] += ti
                nwr = wr * w_re - wi * w_im
                wi = wr * w_im + wi * w_re
                wr = nwr
        length *= 2


def _rfft_mags(samples: list[float]) -> list[float]:
    """|FFT| for real input length BLOCK → BLOCK/2+1 bins."""
    re = list(samples)
    im = [0.0] * BLOCK
    _fft_inplace(re, im)
    half = BLOCK // 2
    return [math.hypot(re[k], im[k]) for k in range(half + 1)]


def _hann(n: int) -> list[float]:
    if n == 1:
        return [1.0]
    return [0.5 - 0.5 * math.cos(2.0 * math.pi * i / (n - 1)) for i in range(n)]


_HANN = _hann(BLOCK)


# ── feature helpers ─────────────────────────────────────────────────

def _band_energy(mags: list[float], rate: int, lo: float, hi: float) -> float:
    n = len(mags)
    df = rate / BLOCK
    total = 0.0
    for k, m in enumerate(mags):
        f = k * df
        if lo <= f < hi:
            total += m * m
    return total


def _spectral_shape(mags: list[float], rate: int) -> dict[str, float]:
    df = rate / BLOCK
    freqs = [k * df for k in range(len(mags))]
    power = [m * m for m in mags]
    s = sum(power) or 1e-20
    centroid = sum(f * p for f, p in zip(freqs, power)) / s
    # bandwidth (2nd moment around centroid)
    bw = math.sqrt(sum(((f - centroid) ** 2) * p for f, p in zip(freqs, power)) / s)
    # rolloff 85%
    target = 0.85 * s
    acc = 0.0
    rolloff = freqs[-1]
    for f, p in zip(freqs, power):
        acc += p
        if acc >= target:
            rolloff = f
            break
    # flatness: geo mean / arith mean of magnitudes (skip DC)
    body = [max(m, 1e-20) for m in mags[1:]]
    log_sum = sum(math.log(m) for m in body)
    geo = math.exp(log_sum / len(body))
    arith = sum(body) / len(body)
    flatness = geo / arith if arith > 0 else 0.0
    # dominant bin (ignore DC)
    dom_k = max(range(1, len(mags)), key=lambda k: mags[k])
    return {
        "centroid_hz": centroid,
        "bandwidth_hz": bw,
        "rolloff_hz": rolloff,
        "flatness": flatness,
        "dominant_hz": dom_k * df,
    }


def _chroma(mags: list[float], rate: int) -> list[float]:
    """12 pitch-class energies from spectral peaks (A4=440)."""
    chroma = [0.0] * CHROMA_BINS
    df = rate / BLOCK
    for k, m in enumerate(mags):
        if k == 0:
            continue
        f = k * df
        if f < 40.0 or f > 5000.0:
            continue
        # MIDI note number
        midi = 69.0 + 12.0 * math.log2(f / 440.0)
        pc = int(round(midi)) % 12
        chroma[pc] += m * m
    s = sum(chroma) or 1e-20
    return [c / s for c in chroma]


def _zcr(block: array.array) -> float:
    if len(block) < 2:
        return 0.0
    crosses = 0
    prev = block[0]
    for s in block[1:]:
        if (prev >= 0) != (s >= 0) and (prev != 0 or s != 0):
            crosses += 1
        prev = s
    return crosses / (len(block) - 1)


# ── observer ────────────────────────────────────────────────────────

class RoomObserver:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._samples = array.array("h")
        self._rate = 16000
        self._total = 0
        self._last_feed = 0.0
        self._pending = array.array("h")
        self._energies: list[tuple[float, float]] = []
        self._fluxes: list[tuple[float, float]] = []
        self._onsets: list[float] = []
        self._band_onsets: dict[str, list[float]] = {
            "bass": [], "high": [],
        }
        self._prev_mags: list[float] | None = None
        self._mag_hist: list[list[float]] = []  # for HPSS-lite
        self._last_features: dict = {}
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
        rate = self._rate
        max_e = int(WINDOW_SECONDS * rate / BLOCK)
        while len(self._pending) >= BLOCK:
            block = self._pending[:BLOCK]
            del self._pending[:BLOCK]

            # time-domain
            acc = 0
            peak_i = 0
            for s in block:
                v = s if s >= 0 else -s
                acc += s * s
                if v > peak_i:
                    peak_i = v
            rms = math.sqrt(acc / BLOCK) / 32768.0
            peak = peak_i / 32768.0
            crest = (peak / rms) if rms > 1e-6 else 0.0
            zcr = _zcr(block)

            # STFT frame
            floats = [block[i] / 32768.0 * _HANN[i] for i in range(BLOCK)]
            mags = _rfft_mags(floats)
            shape = _spectral_shape(mags, rate)
            chroma = _chroma(mags, rate)
            bands = {
                name: _band_energy(mags, rate, lo, hi)
                for name, lo, hi in BANDS
            }
            band_sum = sum(bands.values()) or 1e-20
            bands_n = {k: v / band_sum for k, v in bands.items()}

            # spectral flux (half-wave rectified)
            flux = 0.0
            if self._prev_mags is not None:
                for a, b in zip(self._prev_mags, mags):
                    d = b - a
                    if d > 0:
                        flux += d
            self._prev_mags = mags
            # normalize flux roughly by frame energy
            flux_n = flux / (sum(mags) + 1e-9)

            self._energies.append((now, rms))
            self._fluxes.append((now, flux_n))
            if len(self._energies) > max_e:
                self._energies.pop(0)
            if len(self._fluxes) > max_e:
                self._fluxes.pop(0)

            # flux-based global onset
            recent_flux = [f for _, f in self._fluxes[-40:]]
            if len(recent_flux) >= 12:
                floor = sorted(recent_flux)[len(recent_flux) // 2]
                if (flux_n > max(0.02, floor * FLUX_RATIO)
                        and (not self._onsets
                             or now - self._onsets[-1] > ONSET_REFRACTORY)):
                    self._onsets.append(now)
                    if len(self._onsets) > 400:
                        self._onsets.pop(0)

            # band-local onsets (bass vs hats) via band energy jumps
            self._band_onset_tick(now, "bass", bands_n["bass"], 0.12)
            self._band_onset_tick(now, "high",
                                  bands_n["high"] + bands_n["air"], 0.10)

            # HPSS-lite history
            self._mag_hist.append(mags)
            if len(self._mag_hist) > SPEC_HISTORY:
                self._mag_hist.pop(0)
            harm_r, perc_r = self._hpss_ratio()

            self._last_features = {
                "rms": rms,
                "peak": peak,
                "crest": crest,
                "zcr": zcr,
                "flux": flux_n,
                "centroid_hz": shape["centroid_hz"],
                "bandwidth_hz": shape["bandwidth_hz"],
                "rolloff_hz": shape["rolloff_hz"],
                "flatness": shape["flatness"],
                "dominant_hz": shape["dominant_hz"],
                "band_sub": bands_n["sub"],
                "band_bass": bands_n["bass"],
                "band_lowmid": bands_n["lowmid"],
                "band_mid": bands_n["mid"],
                "band_high": bands_n["high"],
                "band_air": bands_n["air"],
                "harmonic_ratio": harm_r,
                "percussive_ratio": perc_r,
                "chroma": chroma,
            }

    def _band_onset_tick(self, now: float, name: str, energy: float,
                         floor: float) -> None:
        hist = self._band_onsets[name]
        # reuse list as ring of (t, e) via parallel energies — store onsets only
        key = f"_prev_band_{name}"
        prev = getattr(self, key, 0.0)
        setattr(self, key, energy)
        if energy > max(floor, prev * 1.7):
            last = hist[-1] if hist else 0.0
            if now - last > ONSET_REFRACTORY:
                hist.append(now)
                if len(hist) > 200:
                    del hist[: len(hist) - 200]

    def _hpss_ratio(self) -> tuple[float, float]:
        """Median-filter HPSS-lite on recent magnitude frames.

        Harmonic ≈ horizontal (time) median; percussive ≈ vertical (freq)
        median. Ratios of energy in each mask. Needs a few frames.
        """
        hist = self._mag_hist
        if len(hist) < 5:
            return 0.5, 0.5
        n_frames = len(hist)
        n_bins = len(hist[0])
        # current frame index
        fi = n_frames - 1
        harm_e = perc_e = 0.0
        tw = min(7, n_frames)  # time window
        fw = 7                 # freq window
        for bin_k in range(n_bins):
            # horizontal median (across time at this bin)
            t0 = max(0, fi - tw + 1)
            h_slice = sorted(hist[t][bin_k] for t in range(t0, fi + 1))
            h_med = h_slice[len(h_slice) // 2]
            # vertical median (across freq at current frame)
            k0 = max(0, bin_k - fw // 2)
            k1 = min(n_bins, bin_k + fw // 2 + 1)
            v_slice = sorted(hist[fi][kk] for kk in range(k0, k1))
            v_med = v_slice[len(v_slice) // 2]
            mag = hist[fi][bin_k]
            if h_med >= v_med:
                harm_e += mag * mag
            else:
                perc_e += mag * mag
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
            bin_id = round(math.log(bpm) / 0.03)
            votes[bin_id] = votes.get(bin_id, 0) + 1
        if not votes:
            return 0.0
        best, count = max(votes.items(), key=lambda kv: kv[1])
        if count < 4:
            return 0.0
        return round(math.exp(best * 0.03), 1)

    def _opm(self, times: list[float], now: float, window: float = 12.0) -> float:
        recent = [t for t in times if now - t <= window]
        return round(len(recent) * (60.0 / window), 1)

    def status(self) -> dict:
        now = time.monotonic()
        with self._lock:
            age = now - self._last_feed if self._last_feed else float("inf")
            second = [e for t, e in self._energies if now - t <= 1.0]
            rms = (math.sqrt(sum(e * e for e in second) / len(second))
                   if second else 0.0)
            peak = max(second) if second else 0.0
            feat = dict(self._last_features)
            chroma = feat.pop("chroma", [0.0] * CHROMA_BINS)
            out = {
                "active": age < 3.0,
                "rms": round(rms, 4),
                "peak": round(peak, 4),
                "onsets_per_minute": self._opm(self._onsets, now),
                "estimated_bpm": self._estimate_bpm(now),
                "seconds_buffered": round(len(self._samples) / self._rate, 1),
                "last_chunk_age": (round(age, 1) if age != float("inf")
                                   else -1.0),
                # spectral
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
                "chroma": [round(c, 4) for c in chroma],
            }
            return out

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
