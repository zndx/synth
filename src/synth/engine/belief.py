"""Minimal DST core — the atelier belief lineage, synth-resident.

Signals → atelier → synth. Flagged for promotion to a shared
constellation component (three consumers now); this is the essential
subset: mass assignments over a frame, Dempster combination, and
source discounting. The novelty here is WHERE α comes from: the
observation ledger's state-aware Brier record (calibration.py), so a
modality that has earned trust in this FSM state carries more of its
mass into combination, and an uncalibrated one is shrunk toward
vacuous — learned discounting where atelier hand-picks constants.

Frames are small (2–4 hypotheses); dict-over-frozenset is plenty.
"""
from __future__ import annotations

from collections.abc import Iterable

Mass = dict[frozenset[str], float]


def vacuous(frame: Iterable[str]) -> Mass:
    return {frozenset(frame): 1.0}


def discount(m: Mass, alpha: float, frame: Iterable[str]) -> Mass:
    """Shafer discounting: keep α of each committed mass, move the rest
    to Θ. α=1 trusts the source fully; α=0 silences it."""
    theta = frozenset(frame)
    out: Mass = {}
    for focal, value in m.items():
        out[focal] = out.get(focal, 0.0) + alpha * value
    out[theta] = out.get(theta, 0.0) + (1.0 - alpha)
    total = sum(out.values()) or 1.0
    return {k: v / total for k, v in out.items()}


def combine(m1: Mass, m2: Mass) -> tuple[Mass, float]:
    """Dempster's rule. Returns (combined, conflict) — conflict (K) is
    surfaced, never hidden: high K means the sources genuinely disagree
    and the caller should say so rather than trust the renormalization."""
    raw: Mass = {}
    conflict = 0.0
    for f1, v1 in m1.items():
        for f2, v2 in m2.items():
            inter = f1 & f2
            if inter:
                raw[inter] = raw.get(inter, 0.0) + v1 * v2
            else:
                conflict += v1 * v2
    if conflict >= 1.0:
        return {}, 1.0
    scale = 1.0 / (1.0 - conflict)
    return {k: v * scale for k, v in raw.items()}, conflict


def belief(m: Mass, hypothesis: str) -> float:
    """Bel({h}) — total mass committed to subsets of {h} (singleton: its
    own mass)."""
    h = frozenset((hypothesis,))
    return sum(v for f, v in m.items() if f <= h)


def plausibility(m: Mass, hypothesis: str) -> float:
    h = frozenset((hypothesis,))
    return sum(v for f, v in m.items() if f & h)
