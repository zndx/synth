"""Firmware-derived facts for the Deluge model.

Extraction targets (all under components/oss-deluge, pinned by the
submodule gitlink):

  src/deluge/io/midi/r_usb_pmidi_descriptor.c   VID/PID, NCABLES
  src/deluge/io/midi/sysex.h                    SysEx command namespaces
  src/deluge/io/midi/midi_device.h:160          1024-byte inbound cap
  src/deluge/storage/smsysex.cpp                verbs, sessions, handles
  src/deluge/hid/hid_sysex.cpp                  screen stream, re-arm
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class FirmwareFacts:
    """Load-bearing device facts, stamped with their derivation."""

    oss_deluge_sha: str
    usb_vid: int
    usb_pid: int
    ncables: int
    sysex_commands: dict[str, int]
    smsysex_verbs: tuple[str, ...]
    sysex_max_bytes: int
    fs_max_handles: int
    screen_rearm_seconds: float
    oled_width: int
    oled_height: int
    derived_from: dict[str, str] = field(default_factory=dict)


def extract_facts() -> FirmwareFacts:
    """Parse the vendored firmware source into FirmwareFacts.

    Not implemented yet — the projector lands with the Deluge engine
    service. Fail loud rather than return placeholder facts.
    """
    raise NotImplementedError(
        "facts extraction not implemented — see extraction targets in the "
        "module docstring and the design note "
        "docs/scratch/2026-08-04/020417_deluge_sysml_model.md"
    )
