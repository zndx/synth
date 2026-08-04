# Synth

Federated gRPC engine with thin CLI/TUI/MCP clients, a keiretsu-themed web
UI with ghostty terminal control, and an airgap-ready Zarf deployment path.
A zndx-constellation project; started 2026-08-03.

**Scope guard:** Apache Kudu, Atlas, and Ranger are deliberately OUT —
they belong to the `signals` project. Synth reaches them only through
federation via the signals-protocol.

## Repository layout

| Path | Purpose |
|---|---|
| `src/synth/` | The package: `engine/` (all business logic; gRPC daemon), `client/` (the only client→engine path), `cli.py` / `app.py` / `mcp_server.py` (thin clients), `gateway/` (REST/WS bridge + ghostty WS proxy) |
| `components/` | Git submodules — **ratified naming** (over gaius/atelier `external/`): `oss-deluge`, `kvasir`, `signals-protocol` |
| `config/` | HOCON `base.conf` — the single source of truth; `secrets/` for SOPS-encrypted files |
| `bin/` | `resolve-config.py`, `preflight.py`, `bump_version.py` |
| `db/` | dbmate migrations (`just migrate-new <name>`; commit `schema.sql`) |
| `policy/` | Conftest gates: `environment/` live; `k8s/`, `tofu/` as modalities land |
| `zarf/` | Airgap package + `scripts/check-closure.py` (SBOM-asserting closure gate) |
| `infra/` | `aws/{tofu,ansible}` — see `infra/README.md` for the conventions |
| `docs/` | mdbook at `current/`; work notes in `scratch/<ISO-date>/HHMMSS_slug.md`; `archive/` |
| `tests/`, `features/` | pytest; behave with `@tier-0` (hermetic) / `@tier-1` (needs devenv, `SYNTH_BDD_TIER1=1`) / `@slow` |
| `ui/` | Web UI; design tokens are provenance-headered copies from cldr-design-template — never edit locally, fix upstream and re-sync |

## Ports (shared-host lattice)

| Surface | Port | Lattice |
|---|---|---|
| engine gRPC | **50351** | gaius 50051 · aegir 50151 · atelier 50251 |
| postgres | 5566 | cyberphy 5438 · gaius 5444 · signals 5455 · atelier 5533 · aegir 5555 |
| qdrant | 6365 http / 6366 grpc | atelier 6333/6334 · gaius 6339/6340 · aegir 6355/6356 |
| gateway | 8391 (uvicorn) · **8392 TLS** (caddy, local CA — getUserMedia needs it) | aegir gateway 8091, caddy 8080 |
| vLLM range | 8300–8399 | gaius 8080 · aegir 8100 · atelier 8200 |
| rustfs | 9000/9001 (devenv-allocated) | always read `RUSTFS_*` env at runtime |

GPU co-tenancy: advisory leases in `/tmp/zndx-gpu-leases`. Pending
follow-up: ratify synth's row in the signals-protocol adopters table.

## Configuration (hard rules)

- Env vars enter ONLY via `${?VAR}` in `config/base.conf`; code reads
  `synth.config.load_config()`, **never `os.environ`**.
- Ritual: `just resolve-config` → `just preflight` → `just policy`.
  Preflight (`bin/preflight.py`) and `policy/environment/synth.rego`
  express the same deny/warn taxonomy; keep them in lockstep.

## Architecture (hard rules)

- **Engine-first** (gaius doctrine): clients parse → `client.call()` →
  format. No business logic, fallbacks, or heavy deps in clients. Every
  engine feature must be reachable and verified via `synth-cli`.
- **Federation law**: `serve()` registers BOTH `synth.engine.SynthEngine`
  and `zndx.engine.v1.Engine` on :50351 (gRPC method paths embed
  package+service — native-only registration gives peers UNIMPLEMENTED).
- Proto ritual: edit `.proto` → `just proto` → implement servicer →
  commit `src/synth/engine/generated/`.

## Secrets

Declared in `secretspec.toml` (never values), provided per environment —
dotenv locally (devenv.yaml default), SOPS/age for committed encrypted
files (`.sops.yaml`, `config/secrets/*.env`). Prefer
`secretspec run -- <cmd>` over exporting into the shell.

## Deployment

`just zarf-build` — SBOMs are REQUIRED (never `--skip-sbom`; the closure
gate asserts them, and fails at build time, never in the air gap). Commit
the realized `*.closure.json` per release. Modalities: laptop (k3d+Tilt)
→ workstation (RKE2) → airgap.

## Deferred (deliberately, 2026-08-03 — revisit when they earn attention)

- GAI:META README footers, guru codes/self-healing, L1–L8 layer enforcement (gaius-isms)
- Tiered CI (docs.yml only for now)
- Worktree-role gating in devenv (aegir)
- cosign/GPG signing (constellation-wide gap; SHA256SUMS today)
- OTel collector + prometheus (enable when the engine emits telemetry)
