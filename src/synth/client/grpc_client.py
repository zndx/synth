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
                  timeout: float = 5.0) -> bool:
        reply = self._deluge.Transport(
            pb.TransportRequest(action=action, bpm=bpm, pattern=pattern),
            timeout=timeout,
        )
        return reply.rolling

    def list_agenda(self, timeout: float = 5.0) -> pb.ListAgendaReply:
        return self._agenda.ListAgenda(pb.ListAgendaRequest(), timeout=timeout)

    def probe_agenda(self, item_id: str, timeout: float = 15.0) -> pb.AgendaItem:
        return self._agenda.ProbeItem(pb.ProbeItemRequest(id=item_id), timeout=timeout).item

    def confirm_agenda(self, item_id: str, satisfied: bool, timeout: float = 5.0) -> pb.AgendaItem:
        return self._agenda.ConfirmItem(
            pb.ConfirmItemRequest(id=item_id, satisfied=satisfied), timeout=timeout
        ).item

    def close(self) -> None:
        self._channel.close()

    def __enter__(self) -> "GrpcEngineClient":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
