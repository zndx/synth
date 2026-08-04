"""Engine client layer — the only path clients take to business logic.

Grows a ``GrpcEngineClient`` with a generic ``async call()`` plus typed
proxies (gaius ``client/`` pattern). Thin clients (CLI/TUI/MCP) import
from here and nowhere deeper.
"""
