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
            frame = await asyncio.to_thread(self._transport.seven_seg)
            since_emit += POLL_INTERVAL
            if frame is not None and (frame != self._last or since_emit >= KEEPALIVE_INTERVAL):
                self._last = frame
                self._emit(frame)
                since_emit = 0.0
            await asyncio.sleep(POLL_INTERVAL)


class DelugeServicer(pb_grpc.DelugeServicer):
    def __init__(self, transport: dt.DelugeTransport, screen: ScreenBroadcaster) -> None:
        self._transport = transport
        self._screen = screen
        self._clock = dt.ClockLeader()

    async def Transport(self, request, context):
        if request.action == "start":
            bpm = request.bpm or 120.0
            pattern = dt.DEMO_PATTERN if request.pattern == "demo" else None
            ok = await asyncio.to_thread(self._clock.start, bpm, pattern)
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


def _agenda_item_pb(item) -> pb.AgendaItem:
    return pb.AgendaItem(
        id=item.id, title=item.title, detail=item.detail, kind=item.kind,
        state=item.state, target=item.target, evidence=item.evidence,
    )


class AgendaServicer(pb_grpc.AgendaServicer):
    def __init__(self, registry: AgendaRegistry) -> None:
        self._registry = registry

    async def ListAgenda(self, request, context):
        return pb.ListAgendaReply(
            items=[_agenda_item_pb(i) for i in self._registry.items],
            current=self._registry.current,
        )

    async def ProbeItem(self, request, context):
        item = await asyncio.to_thread(self._registry.probe, request.id)
        if item is None:
            await context.abort(grpc.StatusCode.NOT_FOUND, f"no agenda item {request.id!r}")
        return pb.ProbeItemReply(item=_agenda_item_pb(item))

    async def ConfirmItem(self, request, context):
        item = self._registry.confirm(request.id, request.satisfied)
        if item is None:
            await context.abort(grpc.StatusCode.NOT_FOUND, f"no agenda item {request.id!r}")
        return pb.ConfirmItemReply(item=_agenda_item_pb(item))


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
    pb_grpc.add_DelugeServicer_to_server(DelugeServicer(transport, screen), server)
    pb_grpc.add_AgendaServicer_to_server(AgendaServicer(AgendaRegistry(transport)), server)
    zpb_grpc.add_EngineServicer_to_server(ZndxEngineServicer(), server)

    bound = server.add_insecure_port(f"{host}:{port}")
    if bound == 0:
        # add_insecure_port returns 0 on bind failure and start() would
        # proceed portless — the atelier stack-review bug class. Fail loud.
        raise SystemExit(f"DENY: could not bind {host}:{port} — is another engine on it?")
    await server.start()
    log.info("synth engine serving on %s:%s (native + zndx.engine.v1)", host, port)
    await server.wait_for_termination()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    asyncio.run(serve())
