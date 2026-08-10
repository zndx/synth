"""REST/WS gateway (:8391) — thin bridge, no business logic.

engine gRPC server-stream -> gateway -> WS fan-out (multi-client:
every attached browser gets every frame; last frame replays on attach).
TLS for LAN clients terminates at caddy :8392 (see devenv.nix).
"""
from __future__ import annotations

import asyncio
import contextlib
import json
import logging
from pathlib import Path

import grpc
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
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


def _agenda_json(proc) -> dict:
    return {
        "id": proc.id, "title": proc.title, "detail": proc.detail,
        "kind": proc.kind, "state": proc.state, "target": list(proc.target),
        "evidence": proc.evidence, "current_step": proc.current_step,
        "steps": [{"instruction": s.instruction, "done": s.done,
                   "items": [{"kind": it.kind, "content": it.content}
                              for it in s.items]}
                  for s in proc.steps],
    }


@app.get("/api/agenda")
async def api_agenda():
    async with grpc.aio.insecure_channel(_ENGINE_TARGET) as channel:
        agenda = pb_grpc.AgendaStub(channel)
        reply = await agenda.ListAgenda(pb.ListAgendaRequest(), timeout=5)
        return {"items": [_agenda_json(i) for i in reply.procedures],
                "current": reply.current}


@app.post("/api/agenda/{item_id}/probe")
async def api_agenda_probe(item_id: str):
    async with grpc.aio.insecure_channel(_ENGINE_TARGET) as channel:
        agenda = pb_grpc.AgendaStub(channel)
        reply = await agenda.ProbeProcedure(
            pb.ProbeProcedureRequest(id=item_id), timeout=300)
        return _agenda_json(reply.procedure)


@app.post("/api/agenda/{item_id}/confirm")
async def api_agenda_confirm(item_id: str, satisfied: bool = True):
    async with grpc.aio.insecure_channel(_ENGINE_TARGET) as channel:
        agenda = pb_grpc.AgendaStub(channel)
        reply = await agenda.ConfirmProcedure(
            pb.ConfirmProcedureRequest(id=item_id, satisfied=satisfied), timeout=5
        )
        return _agenda_json(reply.procedure)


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


# ── card filesystem browsing (Files page) ───────────────────────────
# The card's smsysex dir path is slow and mood-dependent, so listings
# cache aggressively and serve stale-on-error with a marker.
_FS_CACHE: dict[str, tuple[float, list[dict]]] = {}
_FS_TTL = 600.0


@app.get("/api/fs")
async def api_fs(path: str = "/", refresh: int = 0):
    """Atlas-first via the engine's CardModel: instant retained listing,
    background device verification, freshness surfaced."""
    try:
        async with grpc.aio.insecure_channel(_ENGINE_TARGET) as channel:
            deluge = pb_grpc.DelugeStub(channel)
            reply = await deluge.CardListing(
                pb.CardListingRequest(path=path), timeout=10)
            return {"path": path,
                    "entries": [{"name": e.name, "dir": e.is_dir, "size": e.size}
                                for e in reply.entries],
                    "survey": reply.survey or None,
                    "freshness": reply.freshness,
                    "verified_at": reply.verified_at or None}
    except grpc.aio.AioRpcError as err:
        return {"path": path, "entries": [], "error": err.details(),
                "freshness": "engine-unreachable"}


_REFERENCE_DIR = Path(__file__).resolve().parents[3] / "build" / "reference"

_UPLOAD_FORM = """<!doctype html><meta name=viewport content="width=device-width,initial-scale=1">
<title>synth · reference drop</title>
<body style="font-family:system-ui;background:#0b0d10;color:#e6e8ea;display:flex;
flex-direction:column;align-items:center;gap:24px;padding-top:15vh">
<h2 style="margin:0">reference drop</h2>
<p style="color:#9aa0a6;max-width:32ch;text-align:center">Song / kit / synth
XML from the SD card → engine's study pile (build/reference/).</p>
<form method=post enctype=multipart/form-data
  style="display:flex;flex-direction:column;gap:16px;align-items:center">
<input type=file name=files multiple
  style="color:#e6e8ea;border:1px solid #2a2e33;border-radius:8px;padding:12px">
<button style="background:#4ec491;color:#08100c;border:0;border-radius:8px;
padding:12px 28px;font-size:16px">upload</button></form></body>"""


@app.get("/upload")
async def upload_form():
    from fastapi.responses import HTMLResponse
    return HTMLResponse(_UPLOAD_FORM)


@app.post("/upload")
async def upload_files(request: Request):
    from fastapi.responses import HTMLResponse
    form = await request.form()
    _REFERENCE_DIR.mkdir(parents=True, exist_ok=True)
    saved = []
    for item in form.getlist("files"):
        name = Path(getattr(item, "filename", "") or "unnamed").name
        data = await item.read()
        (_REFERENCE_DIR / name).write_bytes(data)
        saved.append(f"{name} ({len(data)} bytes)")
    listing = "".join(f"<li>{s}</li>" for s in saved)
    return HTMLResponse(
        f"<body style='font-family:system-ui;background:#0b0d10;color:#e6e8ea;"
        f"padding:24px'><h3>received</h3><ul>{listing}</ul>"
        f"<a href='/upload' style='color:#4ec491'>more</a></body>")


_FIRMWARE_BIN = (Path(__file__).resolve().parents[3]
                 / "components" / "oss-deluge" / "build" / "Release" / "deluge.bin")


@app.get("/firmware")
async def firmware_download():
    """The latest locally-built firmware, ready for the SD flash ritual."""
    if not _FIRMWARE_BIN.is_file():
        return {"error": "no build at components/oss-deluge/build/Release/deluge.bin"}
    return FileResponse(_FIRMWARE_BIN, filename="deluge-synth-diag.bin",
                        media_type="application/octet-stream")


_OBSERVE_DIR = Path(__file__).resolve().parents[3] / "build" / "observe"
_SAMPLES_DIR = _OBSERVE_DIR / "samples"


@app.post("/api/observe/sample")
async def observe_sample():
    """Freeze the engine's rolling room window into a keepable sample."""
    import shutil
    import time as _time
    src = _OBSERVE_DIR / "latest.wav"
    if not src.is_file():
        return {"error": "no capture window — share a mic on /observe first"}
    age = _time.time() - src.stat().st_mtime
    _SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    name = f"room-{_time.strftime('%Y%m%d-%H%M%S')}.wav"
    shutil.copyfile(src, _SAMPLES_DIR / name)
    return {"name": name, "bytes": (_SAMPLES_DIR / name).stat().st_size,
            "window_age_seconds": round(age, 1)}


@app.get("/api/observe/samples")
async def observe_samples():
    if not _SAMPLES_DIR.is_dir():
        return {"samples": []}
    entries = sorted(_SAMPLES_DIR.glob("room-*.wav"), reverse=True)
    return {"samples": [{"name": e.name, "bytes": e.stat().st_size}
                        for e in entries[:20]]}


@app.get("/samples/{name}")
async def sample_audio(name: str):
    safe = Path(name).name
    target = _SAMPLES_DIR / safe
    if not target.is_file():
        return {"error": "no such sample"}
    return FileResponse(target, media_type="audio/wav", filename=safe)


@app.get("/api/observe/status")
async def api_observe_status():
    async with grpc.aio.insecure_channel(_ENGINE_TARGET) as channel:
        observe = pb_grpc.ObserveStub(channel)
        s = await observe.ObservationStatus(pb.ObservationStatusRequest(), timeout=5)
        return {
            "active": s.active,
            "rms": s.rms,
            "peak": s.peak,
            "onsets_per_minute": s.onsets_per_minute,
            "estimated_bpm": s.estimated_bpm,
            "seconds_buffered": s.seconds_buffered,
            "last_chunk_age": s.last_chunk_age,
            "spectral_centroid_hz": s.spectral_centroid_hz,
            "spectral_rolloff_hz": s.spectral_rolloff_hz,
            "spectral_bandwidth_hz": s.spectral_bandwidth_hz,
            "spectral_flatness": s.spectral_flatness,
            "dominant_hz": s.dominant_hz,
            "zcr": s.zcr,
            "crest": s.crest,
            "flux": s.flux,
            "band_sub": s.band_sub,
            "band_bass": s.band_bass,
            "band_lowmid": s.band_lowmid,
            "band_mid": s.band_mid,
            "band_high": s.band_high,
            "band_air": s.band_air,
            "harmonic_ratio": s.harmonic_ratio,
            "percussive_ratio": s.percussive_ratio,
            "bass_onsets_per_minute": s.bass_onsets_per_minute,
            "hat_onsets_per_minute": s.hat_onsets_per_minute,
            "chroma": list(s.chroma),
        }


async def _close_quietly(ws: WebSocket) -> None:
    with contextlib.suppress(Exception):
        await ws.close()


@app.websocket("/ws/observe")
async def ws_observe(ws: WebSocket) -> None:
    """Browser mic → engine ear. First frame: JSON {"sample_rate": N};
    every later binary frame: PCM16LE mono samples. One gRPC client
    stream per WS session — the bridge stays logic-free."""
    await ws.accept()
    try:
        header = json.loads(await ws.receive_text())
    except (WebSocketDisconnect, ValueError):
        return
    rate = int(header.get("sample_rate", 16000))

    queue: asyncio.Queue[bytes | None] = asyncio.Queue(maxsize=64)

    async def chunks():
        while True:
            data = await queue.get()
            if data is None:
                return
            yield pb.AudioChunk(pcm16=data, sample_rate=rate)

    async with grpc.aio.insecure_channel(_ENGINE_TARGET) as channel:
        stub = pb_grpc.ObserveStub(channel)
        upstream = asyncio.ensure_future(stub.ObserveAudio(chunks()))
        # If the engine goes away mid-stream, close the WS so the browser
        # STOPS (and shows it) instead of streaming into a dead relay.
        upstream.add_done_callback(
            lambda _f: asyncio.ensure_future(_close_quietly(ws)))
        try:
            while True:
                msg = await ws.receive()
                if msg.get("type") == "websocket.disconnect":
                    break
                data = msg.get("bytes")
                if data:
                    with contextlib.suppress(asyncio.QueueFull):
                        queue.put_nowait(data)  # overloaded: drop, not block
        except WebSocketDisconnect:
            pass
        finally:
            await queue.put(None)
            with contextlib.suppress(Exception):
                summary = await upstream
                log.info("observe stream closed: %.1fs ingested", summary.seconds)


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
