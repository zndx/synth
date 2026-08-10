"""Observation ledger — state-aware calibration for observer functions.

Every probe/watch verdict is a FORECAST: a proposition ("card-quiet")
with the observer's implied confidence. Outcomes arrive later — a human
confirm (gold) or a downstream success that could only happen if the
claim was true (silver). Scoring resolved forecasts per (observer,
FSM-state bucket, epoch) yields a state-aware Brier score, which is the
empirical input DST discounting wants: an observer with a poor record
in a given state gets its mass discounted toward vacuous before
combination, instead of a hand-picked constant.

Epoch = (firmware version, engine rev). Both drift — a probe rewritten
last commit or a device reflashed last night has no track record; low
sample counts in the current epoch mean heavy discounting, which is
honest ignorance, not failure.

The rows are aegir-items: small, self-contained, comparable — the same
shape the Aperture consumes.
"""
from __future__ import annotations

import json
import subprocess
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path

LEDGER_FILE = Path(__file__).resolve().parents[3] / "build" / "state" / "observations.jsonl"

# Verdict → implied confidence in the procedure's proposition being TRUE.
# Lives here (not in the probes) so the mapping is auditable in one place;
# probes that mature into emitting real belief assignments can bypass it.
VERDICT_P = {
    "satisfied": 0.85,
    "unverified": 0.15,
    "blocked": 0.10,
    "vacuous": 0.50,     # explicitly unmeasurable (e.g. straggler drain)
}


def _engine_rev() -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, timeout=5,
            cwd=Path(__file__).parent,
        ).stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def depth_bucket(items_depth: int) -> str:
    """How much corroborating momentum the procedure has accumulated —
    the '100 step-items deep' axis. A negative verdict landing in 'deep'
    territory deserves salt; the same verdict at 'cold' start does not."""
    if items_depth == 0:
        return "cold"
    if items_depth <= 3:
        return "warming"
    if items_depth <= 10:
        return "rolling"
    return "deep"


@dataclass
class Observation:
    id: str
    ts: float
    observer: str            # e.g. "probe:card-quiet", "watch:display"
    proposition: str         # what the claim asserts, e.g. "card-quiet"
    p: float                 # observer's implied confidence claim is TRUE
    verdict: str
    evidence: str
    procedure: str           # FSM context: focal procedure at claim time
    step: int
    items_depth: int         # accumulated observation-items in flight
    firmware: str
    engine_rev: str
    elapsed_ms: float | None = None
    outcome: bool | None = None      # resolved truth of the proposition
    resolver: str | None = None      # "human-confirm" | "downstream:<id>"
    resolved_ts: float | None = None
    meta: dict = field(default_factory=dict)


class ObservationLedger:
    """Append-only JSONL; resolutions append correction rows keyed by id
    (the file stays immutable history — belief revisions are themselves
    events). Reads fold corrections onto their observations."""

    def __init__(self, path: Path = LEDGER_FILE) -> None:
        self._path = path
        self._rev = _engine_rev()

    def record(self, observer: str, proposition: str, verdict: str,
               evidence: str, procedure: str = "", step: int = -1,
               items_depth: int = 0, firmware: str = "",
               elapsed_ms: float | None = None,
               p: float | None = None, **meta) -> str:
        obs = Observation(
            id=uuid.uuid4().hex[:12], ts=time.time(), observer=observer,
            proposition=proposition,
            p=VERDICT_P.get(verdict, 0.5) if p is None else p,
            verdict=verdict, evidence=evidence, procedure=procedure,
            step=step, items_depth=items_depth, firmware=firmware,
            engine_rev=self._rev, elapsed_ms=elapsed_ms, meta=meta,
        )
        self._append(asdict(obs))
        return obs.id

    def resolve(self, proposition: str, outcome: bool, resolver: str,
                window_s: float = 3600.0) -> int:
        """Resolve open claims about `proposition` made within the window.
        Human confirms are gold; downstream successes silver — the
        resolver string records which."""
        cutoff = time.time() - window_s
        resolved = 0
        for obs in self._load().values():
            if (obs.get("proposition") == proposition
                    and obs.get("outcome") is None
                    and obs.get("ts", 0) >= cutoff
                    and not obs.get("_correction")):
                self._append({"_correction": True, "id": obs["id"],
                              "outcome": outcome, "resolver": resolver,
                              "resolved_ts": time.time()})
                resolved += 1
        return resolved

    def report(self) -> list[dict]:
        """Brier per (observer, depth bucket, epoch) over resolved rows,
        plus open counts — small samples surface as low n, which callers
        must read as 'discount heavily', not 'trust the number'."""
        groups: dict[tuple, dict] = {}
        for obs in self._load().values():
            key = (obs["observer"], depth_bucket(obs.get("items_depth", 0)),
                   obs.get("firmware", ""), obs.get("engine_rev", ""))
            g = groups.setdefault(key, {"n": 0, "resolved": 0, "sse": 0.0})
            g["n"] += 1
            if obs.get("outcome") is not None:
                g["resolved"] += 1
                g["sse"] += (obs["p"] - (1.0 if obs["outcome"] else 0.0)) ** 2
        return [
            {"observer": k[0], "depth": k[1], "firmware": k[2],
             "engine_rev": k[3], "n": g["n"], "resolved": g["resolved"],
             "brier": round(g["sse"] / g["resolved"], 4) if g["resolved"] else None}
            for k, g in sorted(groups.items())
        ]

    def score(self, observer: str, items_depth: int) -> tuple[float | None, int]:
        """Live state-aware Brier for this observer at this depth in the
        current engine epoch: (brier, n_resolved). (None, 0) = no track
        record yet — surface as uncalibrated, never as trustworthy."""
        bucket = depth_bucket(items_depth)
        sse, n = 0.0, 0
        for obs in self._load().values():
            if (obs.get("observer") == observer
                    and depth_bucket(obs.get("items_depth", 0)) == bucket
                    and obs.get("engine_rev") == self._rev
                    and obs.get("outcome") is not None):
                n += 1
                sse += (obs["p"] - (1.0 if obs["outcome"] else 0.0)) ** 2
        return (round(sse / n, 3) if n else None), n

    def discount_alpha(self, observer: str, items_depth: int,
                       prior: float = 0.5, k: float = 2.0) -> tuple[float, str]:
        """Ledger → DST discount factor: α = shrunk(1 − Brier). With no
        resolved samples this returns the prior (honest ignorance —
        heavy shrink toward vacuous); as the observer earns record in
        this state/epoch, its own calibration takes over. Returns
        (α, provenance-string) so evidence lines can show their work."""
        brier, n = self.score(observer, items_depth)
        if brier is None:
            return prior, f"α={prior:.2f} (uncalibrated)"
        alpha = (n / (n + k)) * (1.0 - brier) + (k / (n + k)) * prior
        return alpha, f"α={alpha:.2f} (Brier {brier:.2f}/n={n})"

    def salt(self, observer: str, items_depth: int) -> str | None:
        """The grain of salt: should a NEGATIVE verdict from this observer,
        at this procedure depth, be tempered? Returns a human-readable
        annotation, or None if the verdict deserves full weight.

        Cold-start rule until Brier samples accumulate: any negative
        verdict at rolling/deep momentum gets salted — corroborating
        items are combined mass the single timeout must overcome. Once
        the epoch has resolved samples, the observer's own record speaks."""
        bucket = depth_bucket(items_depth)
        if bucket in ("rolling", "deep"):
            record = [r for r in self.report()
                      if r["observer"] == observer and r["depth"] == bucket
                      and r["engine_rev"] == self._rev and r["brier"] is not None]
            if record and record[0]["brier"] < 0.1 and record[0]["resolved"] >= 5:
                return None      # well-calibrated here — believe it
            return (f"salted: {items_depth} corroborating items in flight; "
                    f"observer uncalibrated at depth '{bucket}' this epoch")
        return None

    # ── plumbing ──────────────────────────────────────────────────────
    def _append(self, row: dict) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a") as f:
            f.write(json.dumps(row, separators=(",", ":")) + "\n")

    def _load(self) -> dict[str, dict]:
        rows: dict[str, dict] = {}
        try:
            with self._path.open() as f:
                for line in f:
                    try:
                        row = json.loads(line)
                    except ValueError:
                        continue
                    if row.get("_correction"):
                        rows.get(row.get("id", ""), {}).update(
                            outcome=row.get("outcome"),
                            resolver=row.get("resolver"),
                            resolved_ts=row.get("resolved_ts"))
                    elif "id" in row:
                        # Vocabulary epoch 2026-08-09: 'theory:' became
                        # 'activation:' (RETE reading). Alias at read time
                        # so earned records survive the rename.
                        obs = row.get("observer", "")
                        if obs.startswith("theory:"):
                            row["observer"] = "activation:" + obs[7:]
                        rows[row["id"]] = row
        except OSError:
            pass
        return rows
