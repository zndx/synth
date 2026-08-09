"""HID injection vocabulary — the host side of firmware cases 3/4/5.

Button coordinates are copied from the firmware's definitions
(oss-deluge src/definitions_cxx.hpp, rch/smsysex-diag branch); the
firmware encodes them with button::fromXY = 144 + 9y + x, we just send
raw (x, y) and let it do the math. Encoder indices mirror
functionEncoderAt: 0=scrollY 1=scrollX 2=tempo 3=select.
"""

# name -> (x, y) as defined in definitions_cxx.hpp
BUTTONS: dict[str, tuple[int, int]] = {
    "affect-entire": (3, 0),
    "song": (3, 1),          # sessionView
    "clip": (3, 2),          # clipView
    "keyboard": (3, 3),
    "synth": (5, 0),
    "kit": (5, 1),
    "midi": (5, 2),
    "cv": (5, 3),
    "scale": (6, 0),
    "load": (6, 1),
    "cross-screen": (6, 2),
    "save": (6, 3),
    "learn": (7, 0),
    "back": (7, 1),
    "sync-scaling": (7, 2),
    "tap-tempo": (7, 3),
    "shift": (8, 0),
    "triplets": (8, 1),
    "record": (8, 2),
    "play": (8, 3),
    "x-enc": (0, 1),
    "y-enc": (0, 0),
    "tempo-enc": (4, 1),
    "select-enc": (4, 3),    # pressing the select encoder
    "mod0-enc": (0, 2),
    "mod1-enc": (0, 3),
}

ENCODERS: dict[str, int] = {
    "scroll-y": 0,
    "scroll-x": 1,
    "tempo": 2,
    "select": 3,
}

HID_SYSEX_PREFIX = bytes([0xF0, 0x00, 0x21, 0x7B, 0x01, 0x02])  # command 2 = HID


def button_bytes(name: str, on: bool) -> bytes:
    x, y = BUTTONS[name]
    return HID_SYSEX_PREFIX + bytes([3, x, y, 1 if on else 0, 0xF7])


def pad_bytes(x: int, y: int, on: bool) -> bytes:
    return HID_SYSEX_PREFIX + bytes([4, x, y, 1 if on else 0, 0xF7])


def encoder_bytes(name: str, detents: int) -> bytes:
    detents = max(-63, min(63, detents))
    return HID_SYSEX_PREFIX + bytes([5, ENCODERS[name], 64 + detents, 0xF7])
