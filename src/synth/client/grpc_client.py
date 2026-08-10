"""GrpcEngineClient — the only path clients take to the engine.

Thin clients (CLI/TUI/MCP/gateway) import from here and nowhere deeper.
"""
from __future__ import annotations

from collections.abc import Iterator

import grpc

from synth.config import get_int, get_str
from synth.engine.generated import synth_engine_pb2 as pb
from synth.engine.generated import synth_engine_pb2_grpc as pb_grpc


class GrpcEngineClient:
    def __init__(self, host: str | None = None, port: int | None = None) -> None:
        host = host or get_str("synth.engine.grpc.host")
        port = port or get_int("synth.engine.grpc.port")
        self._channel = grpc.insecure_channel(f"{host}:{port}")
        self._engine = pb_grpc.SynthEngineStub(self._channel)
        self._deluge = pb_grpc.DelugeStub(self._channel)
        self._agenda = pb_grpc.AgendaStub(self._channel)
        self._observe = pb_grpc.ObserveStub(self._channel)

    def observation_status(self, timeout: float = 5.0) -> pb.ObservationStatusReply:
        return self._observe.ObservationStatus(
            pb.ObservationStatusRequest(), timeout=timeout)

    def hid(self, events: list[tuple], timeout: float = 30.0) -> None:
        """events: (kind, a, b, on, delay_ms) — 3=button 4=pad 5=encoder."""
        request = pb.HidRequest()
        for kind, a, b, on, delay_ms in events:
            request.events.add(kind=kind, a=a, b=b, on=on, delay_ms=delay_ms)
        self._deluge.Hid(request, timeout=timeout)

    def fs_dir(self, path: str, timeout: float = 120.0) -> pb.FsDirReply:
        return self._deluge.FsDir(pb.FsDirRequest(path=path), timeout=timeout)

    def fs_read(self, path: str) -> Iterator[bytes]:
        for chunk in self._deluge.FsRead(pb.FsReadRequest(path=path)):
            yield chunk.data

    def fs_write(self, path: str, data: bytes, timeout: float = 300.0) -> int:
        def chunks():
            first = True
            for i in range(0, len(data) or 1, 512):
                yield pb.FsWriteChunk(path=path if first else "",
                                      data=data[i:i + 512])
                first = False
        return self._deluge.FsWrite(chunks(), timeout=timeout).bytes_written

    def engine_status(self, timeout: float = 5.0) -> pb.EngineStatusReply:
        return self._engine.EngineStatus(pb.EngineStatusRequest(), timeout=timeout)

    def device_status(self, timeout: float = 10.0) -> pb.DeviceStatusReply:
        return self._deluge.DeviceStatus(pb.DeviceStatusRequest(), timeout=timeout)

    def stream_screen(self) -> Iterator[pb.ScreenFrame]:
        yield from self._deluge.StreamScreen(pb.StreamScreenRequest())

    def popup(self, timeout: float = 5.0) -> None:
        self._deluge.Popup(pb.PopupRequest(), timeout=timeout)

    def send_midi(self, cable: int, data: bytes, timeout: float = 5.0) -> None:
        self._deluge.SendMidi(pb.SendMidiRequest(cable=cable, data=data),
                              timeout=timeout)

    def transport(self, action: str, bpm: float = 0.0, pattern: str = "",
                  groove: dict | None = None, timeout: float = 5.0) -> bool:
        request = pb.TransportRequest(action=action, bpm=bpm, pattern=pattern)
        if groove is not None:
            request.pattern_data.name = groove.get("name", "")
            request.pattern_data.bar_ticks = groove.get("bar_ticks", 96)
            for e in groove.get("events", []):
                request.pattern_data.events.add(
                    tick=e["tick"], note=e["note"], velocity=e.get("vel", 96),
                    duration=e.get("dur", 6), channel=e.get("ch", 0),
                )
        reply = self._deluge.Transport(request, timeout=timeout)
        return reply.rolling

    def list_agenda(self, timeout: float = 5.0) -> pb.ListAgendaReply:
        return self._agenda.ListAgenda(pb.ListAgendaRequest(), timeout=timeout)

    def probe_agenda(self, item_id: str, timeout: float = 300.0) -> pb.Procedure:
        return self._agenda.ProbeProcedure(
            pb.ProbeProcedureRequest(id=item_id), timeout=timeout).procedure

    def confirm_agenda(self, item_id: str, satisfied: bool, timeout: float = 5.0) -> pb.Procedure:
        return self._agenda.ConfirmProcedure(
            pb.ConfirmProcedureRequest(id=item_id, satisfied=satisfied), timeout=timeout
        ).procedure

    def close(self) -> None:
        self._channel.close()

    def __enter__(self) -> "GrpcEngineClient":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
