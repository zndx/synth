"""synth CLI — thin client (parse → client call → format).

The CLI is the verification harness: every engine feature must be
reachable and verified through it (gaius doctrine).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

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
    groove = None
    bpm = args.bpm
    if getattr(args, "groove", None):
        with open(args.groove) as f:
            groove = json.load(f)
        if not bpm:
            bpm = groove.get("bpm", 0.0)  # file tempo unless --bpm overrides
    rolling = client.transport(args.transport_action, bpm, args.pattern, groove)
    if args.transport_action == "start":
        if groove is not None:
            bars = groove.get("bar_ticks", 96) / 96
            seq = (f" · groove '{groove.get('name', args.groove)}' "
                   f"({len(groove.get('events', []))} events, {bars:g} bars)")
        else:
            seq = f" · sequencing '{args.pattern}'" if args.pattern else ""
        print(f"transport rolling — engine is clock leader @ {bpm or 120:g} BPM{seq}")
    else:
        print("transport stopped")
    return 0 if (rolling == (args.transport_action == "start")) else 1


def _cmd_observe_status(client: GrpcEngineClient, as_json: bool) -> int:
    s = client.observation_status()
    if as_json:
        print(json.dumps({
            "active": s.active, "rms": s.rms, "peak": s.peak,
            "onsets_per_minute": s.onsets_per_minute,
            "estimated_bpm": s.estimated_bpm,
            "seconds_buffered": s.seconds_buffered,
            "last_chunk_age": s.last_chunk_age,
            "spectral_centroid_hz": s.spectral_centroid_hz,
            "spectral_rolloff_hz": s.spectral_rolloff_hz,
            "spectral_bandwidth_hz": s.spectral_bandwidth_hz,
            "spectral_flatness": s.spectral_flatness,
            "dominant_hz": s.dominant_hz,
            "zcr": s.zcr, "crest": s.crest, "flux": s.flux,
            "band_sub": s.band_sub, "band_bass": s.band_bass,
            "band_lowmid": s.band_lowmid, "band_mid": s.band_mid,
            "band_high": s.band_high, "band_air": s.band_air,
            "harmonic_ratio": s.harmonic_ratio,
            "percussive_ratio": s.percussive_ratio,
            "bass_onsets_per_minute": s.bass_onsets_per_minute,
            "hat_onsets_per_minute": s.hat_onsets_per_minute,
            "chroma": list(s.chroma),
        }))
        return 0
    if not s.active:
        print("ear: no capture attached (open /observe in a browser on the LAN)")
        return 1
    bpm = f"{s.estimated_bpm:g} BPM heard" if s.estimated_bpm else "tempo: listening…"
    print(f"ear: live · rms {s.rms:.3f} · peak {s.peak:.3f} · "
          f"{s.onsets_per_minute:g} onsets/min · {bpm} · "
          f"{s.seconds_buffered:g}s buffered")
    print(f"  spectrum: centroid {s.spectral_centroid_hz:g} Hz · "
          f"dom {s.dominant_hz:g} Hz · rolloff {s.spectral_rolloff_hz:g} · "
          f"flat {s.spectral_flatness:.3f} · flux {s.flux:.3f}")
    print(f"  bands: sub {s.band_sub:.2f} bass {s.band_bass:.2f} "
          f"lowmid {s.band_lowmid:.2f} mid {s.band_mid:.2f} "
          f"high {s.band_high:.2f} air {s.band_air:.2f}")
    print(f"  texture: harm {s.harmonic_ratio:.2f} / perc {s.percussive_ratio:.2f} · "
          f"bass-onsets {s.bass_onsets_per_minute:g}/min · "
          f"hat-onsets {s.hat_onsets_per_minute:g}/min · "
          f"crest {s.crest:.2f} zcr {s.zcr:.3f}")
    if s.chroma:
        names = "C C# D D# E F F# G G# A A# B".split()
        top = sorted(range(12), key=lambda i: s.chroma[i] if i < len(s.chroma) else 0,
                     reverse=True)[:3]
        bits = [f"{names[i]}:{s.chroma[i]:.2f}" for i in top if i < len(s.chroma)]
        print(f"  chroma top: {', '.join(bits)}")
    return 0


def _cmd_deluge_hid(client: GrpcEngineClient, args) -> int:
    from synth.engine.hid import BUTTONS, ENCODERS
    if args.hid_action == "press":
        if args.button not in BUTTONS:
            print(f"unknown button {args.button!r}; one of: {', '.join(sorted(BUTTONS))}",
                  file=sys.stderr)
            return 1
        x, y = BUTTONS[args.button]
        client.hid([(3, x, y, True, args.hold), (3, x, y, False, 0)])
        print(f"pressed [{args.button}] ({args.hold}ms)")
    elif args.hid_action == "pad":
        client.hid([(4, args.pad_x, args.pad_y, True, args.hold),
                    (4, args.pad_x, args.pad_y, False, 0)])
        print(f"tapped pad ({args.pad_x},{args.pad_y})")
    else:
        client.hid([(5, ENCODERS[args.encoder], args.detents, False, 0)])
        print(f"turned {args.encoder} {args.detents:+d}")
    return 0


def _cmd_deluge_fs(client: GrpcEngineClient, args, as_json: bool) -> int:
    if args.fs_action == "ls":
        reply = client.fs_dir(args.fs_path)
        if as_json:
            print(json.dumps([{"name": e.name, "dir": e.is_dir, "size": e.size}
                              for e in reply.entries]))
            return 0
        for e in sorted(reply.entries, key=lambda e: (not e.is_dir, e.name.lower())):
            kind = "<dir>" if e.is_dir else f"{e.size:>9}"
            print(f"{kind}  {e.name}")
        print(f"({len(reply.entries)} entries in {args.fs_path})")
        return 0
    if args.fs_action == "put":
        data = Path(args.local_path).read_bytes()
        n = client.fs_write(args.fs_path, data)
        if as_json:
            print(json.dumps({"path": args.fs_path, "bytes": n,
                              "sha256": __import__("hashlib").sha256(data).hexdigest()}))
        else:
            print(f"{args.local_path} -> {args.fs_path} ({n} bytes)")
        return 0
    if args.fs_action == "rm":
        from synth.engine.generated import synth_engine_pb2 as pb
        client._deluge.FsOp(pb.FsOpRequest(op=pb.FsOpRequest.DELETE, path=args.fs_path))
        print(f"deleted {args.fs_path}")
        return 0
    # cat
    sink = open(args.out, "wb") if args.out else sys.stdout.buffer
    total = 0
    try:
        for block in client.fs_read(args.fs_path):
            sink.write(block)
            total += len(block)
    finally:
        if args.out:
            sink.close()
            print(f"{args.fs_path} -> {args.out} ({total} bytes)")
    return 0


_STATE_GLYPH = {"satisfied": "✓", "pending": "○", "unverified": "◔",
                "blocked": "✗", "parked": "◇"}


def _agenda_line(item, focal: bool) -> str:
    glyph = _STATE_GLYPH.get(item.state, "?")
    marker = "▶" if focal else " "
    line = f"{marker} {glyph} [{item.kind}] {item.title}  ({'>'.join(item.target)})"
    if item.evidence:
        line += f"\n      {item.evidence}"
    return line


def _procedure_steps_lines(proc) -> list[str]:
    lines = []
    for i, s in enumerate(proc.steps):
        glyph = "✓" if s.done else ("▶" if i == proc.current_step else "○")
        lines.append(f"      {glyph} step {i+1}: {s.instruction}")
        for item in s.items:
            lines.append(f"          [{item.kind}] {item.content}")
    return lines


def _cmd_calibration(as_json: bool) -> int:
    """State-aware Brier report over the observation ledger (local build
    state — the observers' track record, not a device call)."""
    from synth.engine.calibration import ObservationLedger
    rows = ObservationLedger().report()
    if as_json:
        print(json.dumps(rows))
        return 0
    if not rows:
        print("no observations ledgered yet")
        return 0
    print(f"{'observer':<24} {'depth':<8} {'epoch':<18} {'n':>3} {'res':>3}  brier")
    for r in rows:
        epoch = f"{r['firmware'] or '?'}/{r['engine_rev']}"
        brier = f"{r['brier']:.3f}" if r["brier"] is not None else "  —  (unresolved)"
        print(f"{r['observer']:<24} {r['depth']:<8} {epoch:<18} "
              f"{r['n']:>3} {r['resolved']:>3}  {brier}")
    return 0


def _cmd_fsm(args, as_json: bool) -> int:
    from synth.engine.markov import TransitionLedger
    led = TransitionLedger()
    if args.fsm_action == "surprises":
        rows = led.surprises(args.device)
        if as_json:
            print(json.dumps(rows))
            return 0
        for r in rows:
            print(f"{r['from']} → {r['to']}  action={r['action'] or '∅'} "
                  f"P={r['p_prior']} (n={r['support']})")
        print(f"({len(rows)} surprises on {args.device})")
        return 0
    rows = led.report(args.device)
    if as_json:
        print(json.dumps(rows))
        return 0
    if not rows:
        print(f"no transitions recorded for {args.device} yet")
        return 0
    for r in rows:
        edges = " ".join(f"{to}:{p}" for to, p in list(r["edges"].items())[:4])
        print(f"{r['from']:<18} {str(r['action'] or '∅'):<16} n={r['n']:<4} {edges}")
    return 0


def _cmd_campaign(args) -> int:
    """Write the cargo manifest — the single source the agenda template
    instantiates from. Shas and sizes are computed, never typed."""
    import hashlib
    from synth.engine.agenda import _CAMPAIGN_FILE
    cargo = []
    for name in args.names:
        scratch = Path("build/scratch") / f"{name}.XML"
        if not scratch.is_file():
            print(f"no staged artifact at {scratch}", file=sys.stderr)
            return 1
        data = scratch.read_bytes()
        cargo.append({"name": name, "scratch": str(scratch),
                      "device_path": f"/SONGS/{name}.XML",
                      "sha256": hashlib.sha256(data).hexdigest(),
                      "size": len(data)})
    spec = {"cargo": cargo, "load_target": args.load_target or args.names[-1],
            "bpm": args.bpm, "groove": args.groove}
    _CAMPAIGN_FILE.parent.mkdir(parents=True, exist_ok=True)
    _CAMPAIGN_FILE.write_text(json.dumps(spec, indent=2))
    total = sum(c["size"] for c in cargo)
    print(f"campaign: {len(cargo)} cargo ({total} bytes) → load "
          f"{spec['load_target']} · restart synth-engine to instantiate")
    return 0


def _cmd_agenda(client: GrpcEngineClient, args, as_json: bool) -> int:
    if args.action == "calibration":
        return _cmd_calibration(as_json)
    if args.action == "campaign":
        return _cmd_campaign(args)
    if args.action == "probe":
        item = client.probe_agenda(args.id)
        items, current = [item], item.id
    elif args.action == "confirm":
        item = client.confirm_agenda(args.id, not args.unsatisfied)
        items, current = [item], item.id
    else:
        reply = client.list_agenda()
        items, current = list(reply.procedures), reply.current
    if as_json:
        print(json.dumps([{
            "id": i.id, "title": i.title, "kind": i.kind, "state": i.state,
            "target": list(i.target), "evidence": i.evidence,
        } for i in items]))
    else:
        for i in items:
            print(_agenda_line(i, focal=i.id == current))
            if i.id == current and i.steps:
                for line in _procedure_steps_lines(i):
                    print(line)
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
    observe = sub.add_parser("observe").add_subparsers(dest="action", required=True)
    observe.add_parser("status")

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
    transport.add_argument("--groove", help="JSON groove file (see grooves/)")
    hid = deluge.add_parser("hid").add_subparsers(dest="hid_action", required=True)
    press = hid.add_parser("press")
    press.add_argument("button")
    press.add_argument("--hold", type=int, default=80, help="ms between press and release")
    pad = hid.add_parser("pad")
    pad.add_argument("pad_x", type=int)
    pad.add_argument("pad_y", type=int)
    pad.add_argument("--hold", type=int, default=80)
    turn = hid.add_parser("turn")
    turn.add_argument("encoder", choices=["scroll-y", "scroll-x", "tempo", "select"])
    turn.add_argument("detents", type=int)
    fs = deluge.add_parser("fs").add_subparsers(dest="fs_action", required=True)
    fs_ls = fs.add_parser("ls")
    fs_ls.add_argument("fs_path", nargs="?", default="/")
    fs_cat = fs.add_parser("cat")
    fs_cat.add_argument("fs_path")
    fs_cat.add_argument("-o", "--out", help="write to file instead of stdout")
    fs_put = fs.add_parser("put", help="write a local file to the Deluge over USB")
    fs_put.add_argument("local_path", help="host path to read")
    fs_put.add_argument("fs_path", help="device path, e.g. /SONGS/SONG1013.XML")
    fs_rm = fs.add_parser("rm", help="delete a path on the Deluge card")
    fs_rm.add_argument("fs_path")

    agenda = sub.add_parser("agenda").add_subparsers(dest="action", required=False)
    probe = agenda.add_parser("probe")
    probe.add_argument("id")
    confirm = agenda.add_parser("confirm")
    confirm.add_argument("id")
    confirm.add_argument("--unsatisfied", action="store_true")
    agenda.add_parser("calibration")
    camp = agenda.add_parser("campaign")
    camp.add_argument("names", nargs="+")
    camp.add_argument("--load-target", default="")
    camp.add_argument("--bpm", type=float, default=116.0)
    camp.add_argument("--groove", default="grooves/hearing-damage-breathing.json")
    fsm = sub.add_parser("fsm").add_subparsers(dest="fsm_action", required=True)
    for verb in ("matrix", "surprises"):
        fp = fsm.add_parser(verb)
        fp.add_argument("--device", default="deluge")

    args = parser.parse_args()
    as_json = args.format == "json"

    if args.domain == "fsm":
        return _cmd_fsm(args, as_json)   # local process-model state; no engine call

    try:
        with GrpcEngineClient() as client:
            if args.domain == "engine":
                return _cmd_engine_status(client, as_json)
            if args.domain == "observe":
                return _cmd_observe_status(client, as_json)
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
            if args.action == "hid":
                return _cmd_deluge_hid(client, args)
            if args.action == "fs":
                return _cmd_deluge_fs(client, args, as_json)
            return _cmd_deluge_screen(client, args.follow, as_json)
    except grpc.RpcError as err:
        detail = err.details() or ""
        if err.code() == grpc.StatusCode.UNAVAILABLE and not detail.startswith("smsysex"):
            print("engine unreachable: UNAVAILABLE — is synth-engine running?",
                  file=sys.stderr)
        else:
            print(f"{err.code().name}: {detail}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
