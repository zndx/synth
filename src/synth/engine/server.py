"""synth engine gRPC daemon.

Federation law: BOTH servicers on one port —
  synth.engine.SynthEngine / synth.engine.Deluge   (native surface)
  zndx.engine.v1.Engine                            (shared federation face)
Native-only registration gives wire-identical peers UNIMPLEMENTED.
"""
from __future__ import annotations

import asyncio
import contextlib
import logging

import grpc

import synth
from synth.config import get_int, get_str
from synth.engine import transport as dt
from synth.engine.agenda import AgendaRegistry
from synth.engine.card_model import CardModel
from synth.engine.markov import TransitionLedger
from synth.engine.display_watch import DisplayWatcher
from synth.engine.observe import RoomObserver
from synth.engine.generated import synth_engine_pb2 as pb
from synth.engine.generated import synth_engine_pb2_grpc as pb_grpc
from synth.engine.generated.zndx.engine.v1 import engine_pb2 as zpb
from synth.engine.generated.zndx.engine.v1 import engine_pb2_grpc as zpb_grpc

log = logging.getLogger("synth.engine")

POLL_INTERVAL = 0.15   # 7-seg request/reply is cheap; fast enough that a
                       # scrolling marquee advances ≤2 steps between polls
KEEPALIVE_INTERVAL = 5.0


class ScreenBroadcaster:
    """One device poll loop regardless of subscriber count.

    The transport serializes transactions anyway; N subscribers polling
    independently would just contend on the device for identical frames.
    """

    def __init__(self, transport: dt.DelugeTransport) -> None:
        self._transport = transport
        self._subscribers: set[asyncio.Queue[list[int] | None]] = set()
        self._task: asyncio.Task | None = None
        self._last: list[int] | None = None
        # While >0 the poll loop idles: smsysex replies can lag seconds,
        # and a poll transact opening in that window swallows them (the
        # fresh-fd race). Fs ops hold this for their whole duration.
        self._quiet = 0

    def pause(self) -> None:
        self._quiet += 1

    def resume(self) -> None:
        self._quiet = max(0, self._quiet - 1)

    async def subscribe(self) -> asyncio.Queue[list[int] | None]:
        queue: asyncio.Queue[list[int] | None] = asyncio.Queue(maxsize=8)
        if self._last is not None:
            queue.put_nowait(self._last)  # immediate paint on attach
        self._subscribers.add(queue)
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._poll())
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        self._subscribers.discard(queue)

    def _emit(self, frame: list[int]) -> None:
        for queue in self._subscribers:
            with contextlib.suppress(asyncio.QueueFull):
                queue.put_nowait(frame)  # slow subscriber: drop, not block

    async def _poll(self) -> None:
        since_emit = 0.0
        while self._subscribers:
            if self._quiet:
                await asyncio.sleep(POLL_INTERVAL)
                continue
            try:
                frame = await asyncio.to_thread(self._transport.seven_seg)
            except Exception:
                # Transient device contention must not kill the poll loop —
                # a dead producer starves every subscriber silently.
                # Skip the frame, keep polling.
                log.debug("screen poll: transient read failure", exc_info=True)
                frame = None
            since_emit += POLL_INTERVAL
            if frame is not None and (frame != self._last or since_emit >= KEEPALIVE_INTERVAL):
                self._last = frame
                self._emit(frame)
                since_emit = 0.0
            await asyncio.sleep(POLL_INTERVAL)


def _fs_abort_code(err: Exception) -> grpc.StatusCode:
    if isinstance(err, dt.DelugeFsError) and err.err in (4, 5):
        return grpc.StatusCode.NOT_FOUND
    return grpc.StatusCode.UNAVAILABLE


class DelugeServicer(pb_grpc.DelugeServicer):
    def __init__(self, transport: dt.DelugeTransport, screen: ScreenBroadcaster,
                 transitions=None) -> None:
        self._transport = transport
        self._screen = screen
        self._clock = dt.ClockLeader()
        self._fs = dt.SmSysex(transport)
        self._card = CardModel(self._fs, screen)
        self._transitions = transitions

    async def FsDir(self, request, context):
        self._screen.pause()
        try:
            entries = await asyncio.to_thread(self._fs.dir, request.path)
        except dt.DelugeFsError as err:
            await context.abort(_fs_abort_code(err), str(err))
        finally:
            self._screen.resume()
        reply = pb.FsDirReply()
        for e in entries:
            reply.entries.add(name=e.get("name", ""),
                              is_dir=bool(e.get("attr", 0) & 0x10),
                              size=e.get("size", 0))
        return reply

    async def FsRead(self, request, context):
        self._screen.pause()
        try:
            # Streaming firmware first (one request, device pumps blocks);
            # fall back to block-by-block for pre-streaming builds.
            try:
                data = await asyncio.to_thread(self._fs.read_all, request.path)
                for i in range(0, len(data) or 1, 8192):
                    yield pb.FsChunk(data=data[i:i + 8192])
                return
            except dt.DelugeFsError as err:
                if err.err is not None:  # real fs error, not a timeout
                    await context.abort(_fs_abort_code(err), str(err))
                log.info("readAll unavailable (%s); falling back to block reads", err)
            blocks = self._fs.read_file(request.path)
            while True:
                block = await asyncio.to_thread(next, blocks, None)
                if block is None:
                    break
                yield pb.FsChunk(data=block)
        except dt.DelugeFsError as err:
            await context.abort(_fs_abort_code(err), str(err))
        finally:
            self._screen.resume()

    async def FsWrite(self, request_iterator, context):
        # v1 collects in memory — song XML and presets are small; sample
        # uploads get a streaming bridge when they matter.
        path = None
        payload = bytearray()
        async for chunk in request_iterator:
            if path is None:
                path = chunk.path
            payload += chunk.data
        if not path:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT,
                                "first FsWriteChunk must carry the path")
        self._screen.pause()
        try:
            written = await asyncio.to_thread(
                self._fs.write_file, path, iter([bytes(payload)]))
        except dt.DelugeFsError as err:
            await context.abort(_fs_abort_code(err), str(err))
        finally:
            self._screen.resume()
        return pb.FsWriteReply(bytes_written=written)

    async def FsOp(self, request, context):
        ops = {
            pb.FsOpRequest.DELETE: ("delete", {"path": request.path}),
            pb.FsOpRequest.MKDIR: ("mkdir", {"path": request.path}),
            pb.FsOpRequest.RENAME: ("rename", {"from": request.path, "to": request.target}),
            pb.FsOpRequest.COPY: ("copy", {"from": request.path, "to": request.target}),
            pb.FsOpRequest.MOVE: ("move", {"from": request.path, "to": request.target}),
            pb.FsOpRequest.UTIME: ("utime", {"path": request.path}),
        }
        if request.op not in ops:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, "unknown fs op")
        name, args = ops[request.op]
        self._screen.pause()
        try:
            await asyncio.to_thread(self._fs.op, name, args)
        except dt.DelugeFsError as err:
            await context.abort(_fs_abort_code(err), str(err))
        finally:
            self._screen.resume()
        return pb.FsOpReply()

    async def CardListing(self, request, context):
        info = self._card.listing(request.path)
        reply = pb.CardListingReply(survey=info["survey"],
                                    freshness=info["freshness"],
                                    verified_at=info["verified_at"])
        for e in info["entries"]:
            reply.entries.add(name=e["name"], is_dir=e["dir"], size=e["size"])
        return reply

    async def Transport(self, request, context):
        if request.action == "start":
            bpm = request.bpm or 120.0
            bar_ticks = 96
            pattern = None
            if request.pattern_data.events:
                bar_ticks = request.pattern_data.bar_ticks or 96
                pattern = []
                for e in request.pattern_data.events:
                    if not 1 <= e.velocity <= 127:
                        await context.abort(grpc.StatusCode.INVALID_ARGUMENT,
                                            f"velocity {e.velocity} out of range 1-127 "
                                            f"(note {e.note} @ tick {e.tick})")
                    if e.channel > 15 or e.note > 127 or e.tick >= bar_ticks:
                        await context.abort(grpc.StatusCode.INVALID_ARGUMENT,
                                            f"event out of range: tick {e.tick} note "
                                            f"{e.note} ch {e.channel} (bar_ticks {bar_ticks})")
                    pattern.append((e.tick, e.note, e.velocity, e.duration or 1, e.channel))
            elif request.pattern == "demo":
                pattern = dt.DEMO_PATTERN
            ok = await asyncio.to_thread(self._clock.start, bpm, pattern, bar_ticks)
            if not ok:
                await context.abort(grpc.StatusCode.UNAVAILABLE, "device not reachable")
            return pb.TransportReply(rolling=True)
        await asyncio.to_thread(self._clock.stop)
        return pb.TransportReply(rolling=False)

    async def DeviceStatus(self, request, context):
        card = dt.find_deluge_card()
        if card is None:
            return pb.DeviceStatusReply(connected=False)
        version = await asyncio.to_thread(self._transport.identity)
        return pb.DeviceStatusReply(
            connected=version is not None,
            firmware_version=version or "",
            usb_vid=0x16D0,
            usb_pid=0x0CE2,
            cables=dt.midi_cable_count(card),
        )

    async def Popup(self, request, context):
        await asyncio.to_thread(self._transport.popup)
        return pb.PopupReply()

    async def SendMidi(self, request, context):
        # proto cable is 1-based (1-2 realtime; 3 engine-reserved for SysEx)
        if not 1 <= request.cable <= 2:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT,
                                "cable must be 1 or 2 (3 is engine-reserved for SysEx)")
        ok = await asyncio.to_thread(self._transport.send, bytes(request.data),
                                     request.cable - 1)
        if not ok:
            await context.abort(grpc.StatusCode.UNAVAILABLE, "device not reachable")
        return pb.SendMidiReply()

    async def Hid(self, request, context):
        from synth.engine.hid import HID_SYSEX_PREFIX
        if self._transitions is not None and request.events:
            e0 = request.events[0]
            kind = {3: "button", 4: "pad", 5: "turn"}.get(e0.kind, "?")
            action = (f"{kind}:{e0.a},{e0.b}" if e0.kind != 5
                      else f"{kind}:{e0.a}:{e0.b:+d}")
            self._transitions.note_action("deluge", action)
        for e in request.events:
            if e.kind in (3, 4):
                frame = HID_SYSEX_PREFIX + bytes(
                    [e.kind, e.a & 0x7F, e.b & 0x7F, 1 if e.on else 0, 0xF7])
            elif e.kind == 5:
                detents = max(-63, min(63, e.b))
                frame = HID_SYSEX_PREFIX + bytes([5, e.a & 0x7F, 64 + detents, 0xF7])
            else:
                await context.abort(grpc.StatusCode.INVALID_ARGUMENT,
                                    f"unknown hid kind {e.kind}")
            ok = await asyncio.to_thread(self._transport.send, frame, dt.SYSEX_CABLE)
            if not ok:
                await context.abort(grpc.StatusCode.UNAVAILABLE, "device not reachable")
            if e.delay_ms:
                await asyncio.sleep(e.delay_ms / 1000)
        return pb.HidReply()

    async def StreamScreen(self, request, context):
        queue = await self._screen.subscribe()
        try:
            while True:
                frame = await queue.get()
                if frame is None:
                    break
                yield pb.ScreenFrame(kind=pb.ScreenFrame.SEVEN_SEG, payload=bytes(frame))
        finally:
            self._screen.unsubscribe(queue)


def _procedure_pb(proc) -> pb.Procedure:
    out = pb.Procedure(
        id=proc.id, title=proc.title, detail=proc.detail, kind=proc.kind,
        state=proc.state, target=proc.target, evidence=proc.evidence,
        current_step=proc.current_step,
    )
    for step in proc.steps:
        s = out.steps.add(instruction=step.instruction, done=step.done)
        for item in step.items:
            s.items.add(kind=item.kind, content=item.content)
    return out


class AgendaServicer(pb_grpc.AgendaServicer):
    def __init__(self, registry: AgendaRegistry) -> None:
        self._registry = registry

    async def ListAgenda(self, request, context):
        return pb.ListAgendaReply(
            procedures=[_procedure_pb(i) for i in self._registry.items],
            current=self._registry.current,
        )

    async def ProbeProcedure(self, request, context):
        proc = await asyncio.to_thread(self._registry.probe, request.id)
        if proc is None:
            await context.abort(grpc.StatusCode.NOT_FOUND, f"no procedure {request.id!r}")
        return pb.ProbeProcedureReply(procedure=_procedure_pb(proc))

    async def ConfirmProcedure(self, request, context):
        proc = self._registry.confirm(request.id, request.satisfied)
        if proc is None:
            await context.abort(grpc.StatusCode.NOT_FOUND, f"no procedure {request.id!r}")
        return pb.ConfirmProcedureReply(procedure=_procedure_pb(proc))


class ObserveServicer(pb_grpc.ObserveServicer):
    def __init__(self, observer: RoomObserver) -> None:
        self._observer = observer

    async def ObserveAudio(self, request_iterator, context):
        samples = 0
        rate = 16000
        async for chunk in request_iterator:
            rate = chunk.sample_rate or rate
            samples += await asyncio.to_thread(
                self._observer.feed, chunk.pcm16, rate)
        return pb.ObserveSummary(samples=samples, seconds=samples / rate)

    async def ObservationStatus(self, request, context):
        return pb.ObservationStatusReply(**self._observer.status())


class SynthEngineServicer(pb_grpc.SynthEngineServicer):
    async def EngineStatus(self, request, context):
        capabilities = ["deluge"] if dt.find_deluge_card() is not None else []
        return pb.EngineStatusReply(
            project="synth", version=synth.__version__, capabilities=capabilities
        )


class ZndxEngineServicer(zpb_grpc.EngineServicer):
    """The shared federation face. Complete/Remediate stay UNIMPLEMENTED
    (base-class default) until synth serves a model capability."""

    async def Status(self, request, context):
        endpoints = []
        if dt.find_deluge_card() is not None:
            endpoints.append(zpb.Endpoint(
                capability="deluge", model="", healthy=True,
                detail="Synthstrom Deluge via USB-MIDI (16d0:0ce2)",
            ))
        return zpb.StatusResponse(project="synth", endpoints=endpoints, total_gpus=0)


async def serve() -> None:
    host = get_str("synth.engine.grpc.host")
    port = get_int("synth.engine.grpc.port")

    transport = dt.DelugeTransport()
    screen = ScreenBroadcaster(transport)

    server = grpc.aio.server()
    pb_grpc.add_SynthEngineServicer_to_server(SynthEngineServicer(), server)
    transitions = TransitionLedger()
    deluge_servicer = DelugeServicer(transport, screen, transitions)
    pb_grpc.add_DelugeServicer_to_server(deluge_servicer, server)
    observer = RoomObserver()  # ONE ear: the mic stream and the agenda's
    registry = AgendaRegistry(transport, observer)       # acoustic probes
    pb_grpc.add_AgendaServicer_to_server(AgendaServicer(registry), server)
    pb_grpc.add_ObserveServicer_to_server(ObserveServicer(observer), server)
    zpb_grpc.add_EngineServicer_to_server(ZndxEngineServicer(), server)

    bound = server.add_insecure_port(f"{host}:{port}")
    if bound == 0:
        # add_insecure_port returns 0 on bind failure and start() would
        # proceed portless — the atelier stack-review bug class. Fail loud.
        raise SystemExit(f"DENY: could not bind {host}:{port} — is another engine on it?")
    await server.start()
    # Permanent wire-telemetry observation (7-seg over sysex) feeding
    # the FSM and auto-advancing the agenda on relevant transitions.
    watcher = DisplayWatcher(screen, registry, transitions)
    registry.watcher_tail = watcher.text_tail   # wire tail feeds fusion probes
    registry.screen = screen   # probes pause the poller around streams
    registry.fs = deluge_servicer._fs   # ONE smsysex session engine-wide:
    # fresh per-probe instances shared a sid and their msgid cycles
    # collided — a stale waiter from one instance could eat another's
    # ^readAll ack (the ~50%% per-stream stall coin-flip)
    asyncio.create_task(watcher.run())
    log.info("synth engine serving on %s:%s (native + zndx.engine.v1)", host, port)
    await server.wait_for_termination()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    asyncio.run(serve())
