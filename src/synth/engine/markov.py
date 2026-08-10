"""Transition ledger — the FSM's process model, learned from evidence.

The device FSM is a discrete materialization on a Markov transition
matrix: gestures are actions with probabilistic edges, and spontaneous
phenomena are edges with action=None. Every display transition the
watcher observes becomes a (state, action, next_state) sample — the
training data the DisplayWatcher used to drop on the floor.

This is the PREDICT third of the estimation loop (predict → observe →
update): the smoothed matrix supplies a process prior that joins the
DST fusion as one more mass assignment, and — house rule — the model
itself is a forecaster: each recorded transition carries the
probability the matrix assigned it beforehand, so per-edge calibration
accrues exactly like every other observer's Brier record.

Multi-device by construction: rows carry a device id, matrices are
per-device — additional synthesizers in the MIDI chain feed the same
ledger under their own names.

Epoch discipline as everywhere: firmware commits rewrite the dynamics
(today's dispatcher guard fix changed this very matrix), so rows carry
the engine rev and matrices are consulted per epoch.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from synth.engine.calibration import _engine_rev

TRANSITIONS_FILE = Path(__file__).resolve().parents[3] / "build" / "state" / "transitions.jsonl"

ATTRIBUTION_WINDOW_S = 2.5   # a gesture owns the next transition this long
DIRICHLET_PRIOR = 0.5        # Jeffreys-ish smoothing over observed successors
SURPRISE_P = 0.05            # smoothed P below this (with support) is surprise
SURPRISE_SUPPORT = 8         # matrix rows thinner than this can't be surprised


class TransitionLedger:
    def __init__(self, path: Path = TRANSITIONS_FILE) -> None:
        self._path = path
        self._rev = _engine_rev()
        self._pending: dict[str, tuple[float, str]] = {}   # device -> (ts, action)

    def note_action(self, device: str, action: str) -> None:
        """An injected gesture: the next observed transition on this
        device within the attribution window belongs to it."""
        self._pending[device] = (time.monotonic(), action)

    def record(self, device: str, state_from: str, state_to: str,
               context: str = "") -> float | None:
        """Observe a transition; attribute the pending action if fresh.
        Returns the probability the pre-update matrix assigned this edge
        (None when the row lacks support) — the model's own forecast,
        stored on the row for per-edge calibration."""
        action: str | None = None
        pending = self._pending.get(device)
        if pending and time.monotonic() - pending[0] <= ATTRIBUTION_WINDOW_S:
            action = pending[1]
            del self._pending[device]
        p_prior, support = self._edge_p(device, state_from, action, state_to)
        row = {
            "ts": time.time(), "device": device, "from": state_from,
            "to": state_to, "action": action, "context": context,
            "engine_rev": self._rev, "p_prior": p_prior, "support": support,
            "surprise": (p_prior is not None and support >= SURPRISE_SUPPORT
                         and p_prior < SURPRISE_P),
        }
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a") as f:
            f.write(json.dumps(row, separators=(",", ":")) + "\n")
        return p_prior

    # ── the matrix ────────────────────────────────────────────────────
    def _rows(self) -> list[dict]:
        try:
            with self._path.open() as f:
                return [json.loads(line) for line in f if line.strip()]
        except (OSError, ValueError):
            return []

    def counts(self, device: str) -> dict[tuple[str, str | None], dict[str, int]]:
        out: dict[tuple[str, str | None], dict[str, int]] = {}
        for r in self._rows():
            if r.get("device") != device:
                continue
            key = (r.get("from", ""), r.get("action"))
            out.setdefault(key, {})
            out[key][r.get("to", "")] = out[key].get(r.get("to", ""), 0) + 1
        return out

    def _edge_p(self, device: str, state_from: str, action: str | None,
                state_to: str) -> tuple[float | None, int]:
        row = self.counts(device).get((state_from, action))
        if not row:
            return None, 0
        support = sum(row.values())
        k = len(row) + 1                       # +1: room for the unseen
        p = (row.get(state_to, 0) + DIRICHLET_PRIOR) / (support + DIRICHLET_PRIOR * k)
        return round(p, 4), support

    def predict(self, device: str, state_from: str,
                action: str | None) -> dict[str, float]:
        """Dirichlet-smoothed successor distribution — the process prior
        the fusion can consume as a mass assignment."""
        row = self.counts(device).get((state_from, action))
        if not row:
            return {}
        support = sum(row.values())
        k = len(row) + 1
        return {to: round((c + DIRICHLET_PRIOR) / (support + DIRICHLET_PRIOR * k), 4)
                for to, c in sorted(row.items(), key=lambda kv: -kv[1])}

    def report(self, device: str) -> list[dict]:
        rows = []
        for (frm, action), succ in sorted(self.counts(device).items(),
                                          key=lambda kv: (kv[0][0], kv[0][1] or "")):
            support = sum(succ.values())
            rows.append({"from": frm, "action": action, "n": support,
                         "edges": self.predict(device, frm, action)})
        return rows

    def surprises(self, device: str) -> list[dict]:
        return [r for r in self._rows()
                if r.get("device") == device and r.get("surprise")]
