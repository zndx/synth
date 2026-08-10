#!/usr/bin/env python3
"""Probabilistic hat pass — deterministic spine, breathing skin.

Transforms a composed groove: kick/snare/open-hat accents stay at
p=1.0 (the spine, outside the envelope); the closed-hat layer is
replaced, in every bar that had hats, by a 16th-grid Bernoulli field
(RH's p-vector). Ornaments: one low-p open-hat draw per hat bar plus a
1of4-iterance glitch. Bars without hats stay silent — the generative
envelope is position-aware because the arrangement is.

Per hat bar: E[N] = sum(p) = 9.55, Var = sum(p(1-p)) ~= 3.35 (sigma 1.83).
The p-vector IS the generative model; verification is statistical.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

P_VECTOR = [0.55, 0.75, 0.35, 0.85,
            0.50, 0.70, 0.40, 0.80,
            0.55, 0.75, 0.30, 0.85,
            0.45, 0.65, 0.40, 0.70]

BAR = 96          # groove grid: 96 ticks/bar, 24/quarter -> 16th = 6
SIXTEENTH = 6
HAT, OPEN_HAT = 42, 46
ORNAMENT_SLOT, ORNAMENT_P = 14, 0.25          # the and-of-4 breath
GLITCH_SLOT, GLITCH_ITER = 7, 0x0401          # 1of4: every 4th pass


def main() -> None:
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    groove = json.loads(src.read_text())
    events = groove["events"]

    hats = [e for e in events if e.get("ch", 0) == 0 and e["note"] == HAT]
    spine = [e for e in events if not (e.get("ch", 0) == 0 and e["note"] == HAT)]
    hat_bars = sorted({e["tick"] // BAR for e in hats})

    breathing = []
    for bar in hat_bars:
        base = bar * BAR
        for slot, p in enumerate(P_VECTOR):
            breathing.append({"tick": base + slot * SIXTEENTH, "note": HAT,
                              "vel": int(58 + p * 52), "dur": 3,
                              "ch": 0, "prob": p})
        composed_open = [e["tick"] for e in spine
                         if e.get("ch", 0) == 0 and e["note"] == OPEN_HAT
                         and base <= e["tick"] < base + BAR]
        orn_tick = base + ORNAMENT_SLOT * SIXTEENTH
        if all(abs(orn_tick - t) > 3 for t in composed_open):
            breathing.append({"tick": orn_tick, "note": OPEN_HAT, "vel": 72,
                              "dur": 4, "ch": 0, "prob": ORNAMENT_P})
        glitch_tick = base + GLITCH_SLOT * SIXTEENTH
        if all(abs(glitch_tick - t) > 3 for t in composed_open):
            breathing.append({"tick": glitch_tick, "note": OPEN_HAT, "vel": 66,
                              "dur": 3, "ch": 0, "iter": GLITCH_ITER})

    groove["events"] = sorted(spine + breathing, key=lambda e: e["tick"])
    groove["name"] = groove.get("name", "groove") + "-breathing"
    e_bar = sum(P_VECTOR)
    var_bar = sum(p * (1 - p) for p in P_VECTOR)
    groove["envelope"] = {
        "hat_bars": len(hat_bars), "per_bar_mean": round(e_bar, 2),
        "per_bar_var": round(var_bar, 2),
        "p_vector": P_VECTOR, "ornament_p": ORNAMENT_P,
        "glitch_iterance": GLITCH_ITER,
    }
    dst.write_text(json.dumps(groove, separators=(",", ":")))
    old_hats = len(hats)
    print(f"{dst.name}: {len(hat_bars)} hat bars · {old_hats} fixed hats -> "
          f"{sum(1 for e in breathing if e['note'] == HAT)} Bernoulli slots "
          f"(E={e_bar:.2f}/bar, sigma={var_bar ** 0.5:.2f}) · "
          f"{sum(1 for e in breathing if e['note'] == OPEN_HAT)} ornaments · "
          f"spine {len(spine)} events untouched")


if __name__ == "__main__":
    main()
