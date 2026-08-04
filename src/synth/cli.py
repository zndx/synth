"""synth CLI — thin client (parse → client call → format).

The CLI is the verification harness: every engine feature must be
reachable and verified through it (gaius doctrine).
"""
from __future__ import annotations

import argparse
import json
import sys

import grpc

from synth.client.grpc_client import GrpcEngineClient

# Segment bit map — Derived: oss-deluge@7922933
# src/deluge/hid/display/seven_segment.cpp:44-58
# bit7=dot bit6=top bit5=top-right bit4=bottom-right
# bit3=bottom bit2=bottom-left bit1=top-left bit0=middle


def _render_7seg(digits: list[int]) -> str:
    top, mid, bot = [], [], []
    for d in digits:
        top.append(" _ " if d & 0x40 else "   ")
        mid.append((("|" if d & 0x02 else " ") + ("_" if d & 0x01 else " ")
                    + ("|" if d & 0x20 else " ")))
        bot.append((("|" if d & 0x04 else " ") + ("_" if d & 0x08 else " ")
                    + ("|" if d & 0x10 else " ")) + ("." if d & 0x80 else " "))
    return "\n".join(" ".join(row) for row in (top, mid, bot))


def _cmd_engine_status(client: GrpcEngineClient, as_json: bool) -> int:
    reply = client.engine_status()
    if as_json:
        print(json.dumps({"project": reply.project, "version": reply.version,
                          "capabilities": list(reply.capabilities)}))
    else:
        caps = ", ".join(reply.capabilities) or "none"
        print(f"{reply.project} v{reply.version} · capabilities: {caps}")
    return 0


def _cmd_deluge_status(client: GrpcEngineClient, as_json: bool) -> int:
    reply = client.device_status()
    if as_json:
        print(json.dumps({"connected": reply.connected,
                          "firmware_version": reply.firmware_version,
                          "usb": f"{reply.usb_vid:04x}:{reply.usb_pid:04x}",
                          "cables": reply.cables}))
    elif reply.connected:
        print(f"Deluge · firmware {reply.firmware_version} · "
              f"{reply.usb_vid:04x}:{reply.usb_pid:04x} · {reply.cables} cables")
    else:
        print("Deluge: not connected")
    return 0 if reply.connected else 1


def _cmd_deluge_note(client: GrpcEngineClient, args) -> int:
    import time

    status = 0x90 | (args.channel - 1)
    for i in range(args.count):
        client.send_midi(1, bytes([status, args.note, args.velocity]))
        time.sleep(args.duration)
        client.send_midi(1, bytes([status, args.note, 0]))  # vel 0 = note off
        if i < args.count - 1:
            time.sleep(args.gap)
    print(f"note {args.note} ch{args.channel} vel{args.velocity} ×{args.count}")
    return 0


def _cmd_deluge_cc(client: GrpcEngineClient, args) -> int:
    client.send_midi(1, bytes([0xB0 | (args.channel - 1), args.cc, args.value]))
    print(f"cc {args.cc}={args.value} ch{args.channel}")
    return 0


def _cmd_deluge_transport(client: GrpcEngineClient, args) -> int:
    rolling = client.transport(args.transport_action, args.bpm, args.pattern)
    if args.transport_action == "start":
        seq = f" · sequencing '{args.pattern}'" if args.pattern else ""
        print(f"transport rolling — engine is clock leader @ {args.bpm or 120:g} BPM{seq}")
    else:
        print("transport stopped")
    return 0 if (rolling == (args.transport_action == "start")) else 1


_STATE_GLYPH = {"satisfied": "✓", "pending": "○", "unverified": "◔", "blocked": "✗"}


def _agenda_line(item, focal: bool) -> str:
    glyph = _STATE_GLYPH.get(item.state, "?")
    marker = "▶" if focal else " "
    line = f"{marker} {glyph} [{item.kind}] {item.title}  ({'>'.join(item.target)})"
    if item.evidence:
        line += f"\n      {item.evidence}"
    return line


def _cmd_agenda(client: GrpcEngineClient, args, as_json: bool) -> int:
    if args.action == "probe":
        item = client.probe_agenda(args.id)
        items, current = [item], item.id
    elif args.action == "confirm":
        item = client.confirm_agenda(args.id, not args.unsatisfied)
        items, current = [item], item.id
    else:
        reply = client.list_agenda()
        items, current = list(reply.items), reply.current
    if as_json:
        print(json.dumps([{
            "id": i.id, "title": i.title, "kind": i.kind, "state": i.state,
            "target": list(i.target), "evidence": i.evidence,
        } for i in items]))
    else:
        for i in items:
            print(_agenda_line(i, focal=i.id == current))
    return 0


def _cmd_deluge_screen(client: GrpcEngineClient, follow: bool, as_json: bool) -> int:
    for frame in client.stream_screen():
        digits = list(frame.payload)
        if as_json:
            print(json.dumps({"kind": "seven_seg", "digits": digits}), flush=True)
        else:
            print(_render_7seg(digits) + "\n", flush=True)
        if not follow:
            return 0
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="synth-cli")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    sub = parser.add_subparsers(dest="domain", required=True)

    engine = sub.add_parser("engine").add_subparsers(dest="action", required=True)
    engine.add_parser("status")

    deluge = sub.add_parser("deluge").add_subparsers(dest="action", required=True)
    deluge.add_parser("status")
    deluge.add_parser("popup")
    screen = deluge.add_parser("screen")
    screen.add_argument("--follow", action="store_true")
    note = deluge.add_parser("note")
    note.add_argument("note", type=int)
    note.add_argument("--channel", type=int, default=1)
    note.add_argument("--velocity", type=int, default=100)
    note.add_argument("--duration", type=float, default=0.4)
    note.add_argument("--count", type=int, default=1)
    note.add_argument("--gap", type=float, default=0.1)
    cc = deluge.add_parser("cc")
    cc.add_argument("cc", type=int)
    cc.add_argument("value", type=int)
    cc.add_argument("--channel", type=int, default=1)
    transport = deluge.add_parser("transport")
    transport.add_argument("transport_action", choices=["start", "stop"])
    transport.add_argument("--bpm", type=float, default=0.0)
    transport.add_argument("--pattern", default="", choices=["", "demo"])

    agenda = sub.add_parser("agenda").add_subparsers(dest="action", required=False)
    probe = agenda.add_parser("probe")
    probe.add_argument("id")
    confirm = agenda.add_parser("confirm")
    confirm.add_argument("id")
    confirm.add_argument("--unsatisfied", action="store_true")

    args = parser.parse_args()
    as_json = args.format == "json"

    try:
        with GrpcEngineClient() as client:
            if args.domain == "engine":
                return _cmd_engine_status(client, as_json)
            if args.domain == "agenda":
                return _cmd_agenda(client, args, as_json)
            if args.action == "status":
                return _cmd_deluge_status(client, as_json)
            if args.action == "popup":
                client.popup()
                print("popup sent — watch the display (and the mirror)")
                return 0
            if args.action == "note":
                return _cmd_deluge_note(client, args)
            if args.action == "cc":
                return _cmd_deluge_cc(client, args)
            if args.action == "transport":
                return _cmd_deluge_transport(client, args)
            return _cmd_deluge_screen(client, args.follow, as_json)
    except grpc.RpcError as err:
        print(f"engine unreachable: {err.code().name} — is synth-engine running?",
              file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
