"""REST/WS gateway (:8391) — REST→gRPC bridge plus the ghostty-web
terminal's WebSocket proxy.

Ghostty contract (atelier PR-1 hardening, tracked for upstreaming into
cldr-design-template): assets served locally (no CDN), session-id
persistence, single cleanup path (disposed flag + ws.close + reconnect-timer
clear + observer disconnect), reconnect with a backoff cap.
"""
