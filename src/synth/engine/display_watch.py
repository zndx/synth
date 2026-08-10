"""DisplayWatcher — permanent wire-telemetry observer of the 7-seg.

A permanent internal subscriber to the ScreenBroadcaster that turns raw
7-seg frames into UI-state observations (the FSM's perception layer):

  prompt:<TOKEN>   blinking token (e.g. the NEW confirmation)
  marquee          long text scrolling (a song name)
  static:<TOKEN>   steady window (menu item, number, short name)
  blank            nothing lit

On state TRANSITIONS the watcher informs the AgendaRegistry, which may
auto-run the focal item's probe (edge-triggered, rate-limited) — so a
gesture the human makes on the device advances the agenda without
anyone tapping 'probe'. Belief moves; the page merely reflects it.
"""
from __future__ import annotations

import asyncio
import logging
import time
from collections import deque

from synth.engine.sevenseg import decode_window

log = logging.getLogger("synth.engine")


class DisplayWatcher:
    def __init__(self, screen, agenda, transitions=None) -> None:
        self._screen = screen
        self._agenda = agenda
        self._transitions = transitions   # TransitionLedger (process model)
        self._last_state = ""
        self._tail: deque[str] = deque(maxlen=24)   # recent distinct windows

    def text_tail(self) -> str:
        return " ".join(self._tail)

    @staticmethod
    def _derive(windows: list[str]) -> str:
        import re as _re
        recent = windows[-12:]
        nonempty = [w for w in recent if w]
        if not nonempty:
            return "blank"
        # Firmware error codes (E102 = kit drum without ParamManager —
        # the truncated-file freeze) are load-bearing wire vocabulary.
        if _re.fullmatch(r"E\d{2,3}", nonempty[-1]):
            return f"error:{nonempty[-1]}"
        blanks = sum(1 for w in recent if not w)
        if (blanks >= 2 and len(set(nonempty)) == 1 and len(recent) >= 4):
            return f"prompt:{nonempty[0]}"
        if len(set(nonempty[-8:])) >= 5:
            return "marquee"
        return f"static:{nonempty[-1]}"

    async def run(self) -> None:
        queue = await self._screen.subscribe()
        windows: deque[str] = deque(maxlen=24)
        log.info("display watcher: wire telemetry flowing")
        while True:
            try:
                frame = await asyncio.wait_for(queue.get(), timeout=10.0)
            except asyncio.TimeoutError:
                # Starvation watchdog: the broadcaster's poll task may have
                # died (it restarts on subscribe). Re-attach rather than
                # blocking forever on a dead producer.
                self._screen.unsubscribe(queue)
                queue = await self._screen.subscribe()
                continue
            if frame is None:
                await asyncio.sleep(0.5)
                continue
            window = decode_window(frame).strip()
            windows.append(window)
            if window and (not self._tail or self._tail[-1] != window):
                self._tail.append(window)
            state = self._derive(list(windows))
            if state != self._last_state:
                log.info("display state: %s → %s", self._last_state or "∅", state)
                if self._transitions is not None and self._last_state:
                    p_prior = self._transitions.record(
                        "deluge", self._last_state, state)
                    if p_prior is not None and p_prior < 0.05:
                        log.info("transition surprise: %s → %s (P=%.3f)",
                                 self._last_state, state, p_prior)
                self._last_state = state
                await self._agenda.on_display(state, self.text_tail())
