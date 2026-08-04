"""REST/WS gateway (:8391) — thin bridge, no business logic.

engine gRPC server-stream -> gateway -> WS fan-out (multi-client:
every attached browser gets every frame; last frame replays on attach).
TLS for LAN clients terminates at caddy :8392 (see devenv.nix).
"""
from __future__ import annotations

import asyncio
import contextlib
import logging
from pathlib import Path

import grpc
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

import synth
from synth.config import get_int, get_str
from synth.engine.generated import synth_engine_pb2 as pb
from synth.engine.generated import synth_engine_pb2_grpc as pb_grpc

log = logging.getLogger("synth.gateway")
app = FastAPI(title="synth gateway")

_ENGINE_TARGET = (
    f"{get_str('synth.engine.grpc.host')}:{get_int('synth.engine.grpc.port')}"
)
_UI_DIST = Path(__file__).resolve().parents[3] / "ui" / "dist"


class ScreenRelay:
    """One engine StreamScreen call shared across all WS clients."""

    def __init__(self) -> None:
        self._clients: set[WebSocket] = set()
        self._task: asyncio.Task | None = None
        self.last_frame: dict | None = None

    async def attach(self, ws: WebSocket) -> None:
        self._clients.add(ws)
        if self.last_frame is not None:
            await ws.send_json(self.last_frame)
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._relay())

    def detach(self, ws: WebSocket) -> None:
        self._clients.discard(ws)

    async def _relay(self) -> None:
        while self._clients:
            try:
                async with grpc.aio.insecure_channel(_ENGINE_TARGET) as channel:
                    stub = pb_grpc.DelugeStub(channel)
                    async for frame in stub.StreamScreen(pb.StreamScreenRequest()):
                        if frame.kind == pb.ScreenFrame.SEVEN_SEG:
                            message = {"kind": "seven_seg", "digits": list(frame.payload)}
                            self.last_frame = message
                            for ws in list(self._clients):
                                with contextlib.suppress(Exception):
                                    await ws.send_json(message)
                        if not self._clients:
                            break
            except grpc.aio.AioRpcError as err:
                log.warning("engine stream lost (%s); retrying in 2s", err.code().name)
                await asyncio.sleep(2)


_relay = ScreenRelay()


@app.get("/api/status")
async def api_status():
    status: dict = {
        "gateway": {"version": synth.__version__},
        "engine": {"connected": False},
        "deluge": {"connected": False},
    }
    try:
        async with grpc.aio.insecure_channel(_ENGINE_TARGET) as channel:
            engine = pb_grpc.SynthEngineStub(channel)
            reply = await engine.EngineStatus(pb.EngineStatusRequest(), timeout=5)
            status["engine"] = {
                "connected": True,
                "project": reply.project,
                "version": reply.version,
                "capabilities": list(reply.capabilities),
            }
            deluge = pb_grpc.DelugeStub(channel)
            device = await deluge.DeviceStatus(pb.DeviceStatusRequest(), timeout=10)
            status["deluge"] = {
                "connected": device.connected,
                "firmware_version": device.firmware_version,
                "cables": device.cables,
                "display": "seven_seg",
            }
    except grpc.aio.AioRpcError as err:
        status["engine"]["error"] = err.code().name
    return status


def _agenda_json(item) -> dict:
    return {
        "id": item.id, "title": item.title, "detail": item.detail,
        "kind": item.kind, "state": item.state, "target": list(item.target),
        "evidence": item.evidence,
    }


@app.get("/api/agenda")
async def api_agenda():
    async with grpc.aio.insecure_channel(_ENGINE_TARGET) as channel:
        agenda = pb_grpc.AgendaStub(channel)
        reply = await agenda.ListAgenda(pb.ListAgendaRequest(), timeout=5)
        return {"items": [_agenda_json(i) for i in reply.items], "current": reply.current}


@app.post("/api/agenda/{item_id}/probe")
async def api_agenda_probe(item_id: str):
    async with grpc.aio.insecure_channel(_ENGINE_TARGET) as channel:
        agenda = pb_grpc.AgendaStub(channel)
        reply = await agenda.ProbeItem(pb.ProbeItemRequest(id=item_id), timeout=15)
        return _agenda_json(reply.item)


@app.post("/api/agenda/{item_id}/confirm")
async def api_agenda_confirm(item_id: str, satisfied: bool = True):
    async with grpc.aio.insecure_channel(_ENGINE_TARGET) as channel:
        agenda = pb_grpc.AgendaStub(channel)
        reply = await agenda.ConfirmItem(
            pb.ConfirmItemRequest(id=item_id, satisfied=satisfied), timeout=5
        )
        return _agenda_json(reply.item)


@app.websocket("/ws/screen")
async def ws_screen(ws: WebSocket) -> None:
    await ws.accept()
    await _relay.attach(ws)
    try:
        while True:
            # Inbound frames are ignored for now; receiving keeps
            # disconnect detection prompt.
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        _relay.detach(ws)


if _UI_DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=_UI_DIST / "assets"), name="assets")

    @app.get("/{full_path:path}")
    async def spa(full_path: str):
        candidate = _UI_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(_UI_DIST / "index.html")


def main() -> None:
    import uvicorn

    logging.basicConfig(level=logging.INFO)
    uvicorn.run(
        app,
        host=get_str("synth.gateway.host"),
        port=get_int("synth.gateway.port"),
    )
