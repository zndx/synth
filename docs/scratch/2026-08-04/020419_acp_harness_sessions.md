# ACP harness — session model sketch

Status: DRAFT for review (RH). Companion: `020418_engine_proto_sketch.md`.

## Shape

Engine-first: the **engine** supervises ACP adapter subprocesses (stdio
JSON-RPC); the gateway only bridges WS↔gRPC; the UI renders. This is the
deliberate upgrade over atelier, which calls the Agent SDK in-process
with no protocol layer. Prior art for a terminal ACP frontend: Toad
(Will McGugan) — worth reading before implementation.

```
ghostty (browser) ⇄ WS /ws/terminal/{sid} ⇄ gateway ⇄ Harness.Prompt (gRPC stream)
                                                        ⇄ engine ACP supervisor
                                                            ⇄ grok agent stdio
                                                            ⇄ vibe-acp
                                                            ⇄ claude-agent-acp
```

## Adapters

| Adapter | Launch | Auth (secretspec) | Local vLLM |
|---|---|---|---|
| grok | `grok agent stdio` — built from `components/oss-grok-build` (kvasir-style build; `rch/devenv` branch if patches warranted) | `XAI_API_KEY` (optional; OAuth is interactive-only, not for the harness) | `~/.grok/config.toml` `[model.<alias>] base_url` |
| vibe | `vibe-acp` — **use the zndx fork** (aegir `components/oss-mistral-cli`): carries the `session/new` mcp_servers fix upstream drops | `MISTRAL_API_KEY` (optional) | `[[providers]] api_base` + `[[models]]` in `~/.vibe/config.toml`; `VIBE_HOME` override |
| claude | `claude-agent-acp` (`@agentclientprotocol/claude-agent-acp`, Agent SDK-based) | `ANTHROPIC_API_KEY` **required** — subscription auth is not permitted for embedded apps (Agent SDK policy, verified 2026-08-04) | n/a (Anthropic models only) |

Adapter configs are **materialized, not hand-kept**: engine resolves
capability → vLLM endpoint per signals-protocol (`Status` of local/peer
engines), then writes generated TOML into per-adapter homes under
`build/harness/<adapter>/` (`VIBE_HOME`-style isolation; verify grok's
equivalent env or `--config` flag). HOCON declares the adapter registry
(`synth.harness.adapters{}`); secretspec declares the keys; nothing
reads `os.environ` directly.

## Session model

- One ACP session per terminal session id (atelier's localStorage
  UUID convention carries over — ring-buffer replay and reconnect
  semantics stay identical).
- Adapter processes: one per (adapter, workspace), multiplexing ACP
  sessions where the adapter supports it (vibe: list/fork/close native;
  grok: verify), else one process per session.
- Session lifecycle mirrors atelier's terminal store: 30-min idle sweep,
  detach ≠ destroy, output ring buffer for replay.

## Permissions

ACP `session/request_permission` surfaces **both** ways:
1. Inline ANSI prompt in the terminal (y/n/a) — the fast path.
2. Structured event on the session WS so the UI can render a dialog —
   the same event channel later carries usage/token updates.
Decision routes back via `Harness.RespondPermission`. Default on
timeout: deny (fail-fast; no silent allow). Per-adapter permission
policy (auto-approve read-only tools, etc.) belongs in HOCON, gated by
preflight + policy like everything else.

## Rendering

`SessionUpdate` → ANSI in the engine, reusing atelier's glyph vocabulary
(⚙ tool, ✗ tool error, 💭 thinking, ◈ agent, ✓ done, braille spinner) so
the two interfaces read identically. The gateway stays dumb: bytes in,
bytes out.

## Open questions

1. Workspace trust: vibe exposes ACP workspace-trust extension methods —
   map to a HOCON allowlist (gaius ACP security model precedent:
   mandatory, non-disableable checks).
2. Budget caps: atelier sets `max_budget_usd` on the SDK; ACP has usage
   updates but no universal budget primitive — enforce in the supervisor.
3. Mid-session model switching UX (vibe native `set_session_model`;
   grok `/model` — confirm it's exposed over ACP, not just the TUI).
