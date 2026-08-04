"""Hermetic tests over live-captured frames (device replies 2026-08-04)."""
from synth.engine.transport import parse_7seg, parse_identity, unpack_7seg

LIVE_IDENTITY = bytes.fromhex(
    "b06406b06500b00607b0647fb0657f"  # boot RPN chatter precedes the reply
    "f07e7f0602" "00217b" "01" "000000" "010300" "00f7"
)
LIVE_SEVENSEG = bytes.fromhex("f000217b010241" "0000" "0077053d5b" "f7")


def test_identity_parses_firmware_triple_through_chatter():
    assert parse_identity(LIVE_IDENTITY) == "1.3.0"


def test_7seg_parses_live_frame():
    assert parse_7seg(LIVE_SEVENSEG) == [0x77, 0x05, 0x3D, 0x5B]


def test_unpack_msb_byte_carries_dots():
    # dot on digit 0 only: MSB byte bit0 set
    assert unpack_7seg(bytes([0b0001, 0x7E, 0x30, 0x6D, 0x79]))[0] == 0xFE
    assert unpack_7seg(bytes([0b0001, 0x7E, 0x30, 0x6D, 0x79]))[1:] == [0x30, 0x6D, 0x79]
