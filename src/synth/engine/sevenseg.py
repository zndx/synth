"""Engine-side 7-seg decode — the machine reads its own display.

Port of ui/src/lib/sevenSegFont.ts (both derive from the firmware's
seven_segment.cpp font table). The browser could read the display before the engine
did; autonomous operation needs them HERE.
"""
from __future__ import annotations

import time
from typing import Iterable

NUMBERS = {0x7E: "0", 0x30: "1", 0x6D: "2", 0x79: "3", 0x33: "4",
           0x5B: "5", 0x5F: "6", 0x70: "7", 0x7F: "8", 0x7B: "9"}
_LETTER_SEGS = [0x77, 0x1F, 0x4E, 0x3D, 0x4F, 0x47, 0x5E, 0x37, 0x04,
                0x38, 0x57, 0x0E, 0x55, 0x15, 0x1D, 0x67, 0x73, 0x05,
                0x5B, 0x0F, 0x3E, 0x27, 0x5C, 0x49, 0x3B, 0x6D]
LETTERS = {seg: chr(65 + i) for i, seg in enumerate(_LETTER_SEGS)}


def decode_digit(byte: int, prefer_letters: bool = True) -> str:
    seg = byte & 0x7F
    if seg == 0:
        return " "
    hit = (LETTERS.get(seg) or NUMBERS.get(seg)) if prefer_letters \
        else (NUMBERS.get(seg) or LETTERS.get(seg))
    if hit is not None:
        return hit
    if seg == 0x01:
        return "·"
    return "?"


def decode_window(digits: Iterable[int]) -> str:
    return "".join(decode_digit(b) for b in digits)


def read_display(client, seconds: float = 3.0) -> dict:
    """Watch the mirror for a while; return the stitched text.

    Static names return as the 4-char window; scrolling names stitch via
    single-step shift detection (the browser's bounce-marquee logic,
    simplified — good enough to read preset/song names)."""
    frames: list[list[int]] = []
    deadline = time.monotonic() + seconds
    stream = client.stream_screen()
    try:
        for frame in stream:
            if frame.kind == 3:  # ScreenFrame.SEVEN_SEG
                digits = list(frame.payload)
                if not frames or frames[-1] != digits:
                    frames.append(digits)
            if time.monotonic() > deadline:
                break
    finally:
        with __import__("contextlib").suppress(Exception):
            stream.cancel()

    if not frames:
        return {"text": "", "windows": [], "scrolling": False}

    windows = [decode_window(f).strip() for f in frames]
    text = decode_window(frames[0])
    for prev, cur in zip(frames, frames[1:]):
        for k in (1, 2):
            if cur[: 4 - k] == prev[k:]:
                text += decode_window(cur[4 - k:])
                break
        else:
            text = decode_window(cur)  # fresh content — restart stitch
    return {"text": text.strip(), "windows": windows,
            "scrolling": len(frames) > 2}
