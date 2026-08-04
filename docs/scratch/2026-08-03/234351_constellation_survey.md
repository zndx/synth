# Constellation survey → synth scaffold decisions

Survey of gaius, aegir, atelier, signals, reach, vigil, cyberphy, and
cldr-design-template that seeded this repo's layout, plus the decisions
ratified with RH the same day.

## Load-bearing findings

- **cyberphy's real tree is `/home/rch/local/src/cldr/cybersec`** — the
  `wxs/cyberphy` checkout is an empty clone (no commits). The zarf/airgap
  house standard is far richer than "zarf.yaml + manifests": a
  `converge/` FSM (laws: CLOSURE, CONSERVATION, RECONCILIATION, PARTIAL
  ROLLOUT), `artifacts.manifest.json` + `check-closure.py` build gate with
  a 2 GiB budget, Layer A/B transported-artifact discipline,
  content-derived image tags, operator runbooks with hand-executable
  mirrors of every remediation.
- **Ghostty web control lives in atelier's `ui/`** (ghostty-web WASM), not
  aegir — aegir only requires it. The consolidation plan
  (cldr-design-template `build/ZNDX_CONSOLIDATION_PLAN.md`) tracks porting
  it upstream as the largest template gap. Contract: gateway WS proxy,
  local assets (no CDN), session-id persistence, single-cleanup-path
  hardening.
- **PGlite is nowhere a devenv service** — it is the CAI deploy tier
  (atelier :5440, aegir :5545). Local dev is `services.postgres`; qdrant
  runs as a devenv *process* with a `/healthz` readiness probe (gaius,
  atelier).
- **Federation law** (signals-protocol, 2026-07-03): gRPC method paths
  embed package+service, so every engine registers the shared
  `zndx.engine.v1.Engine` beside its native service on one port.
- **rustfs precedent** is vigil's devenv (`github:rustfs/rustfs` input +
  overlay + `services.rustfs` + wrapped `mc`); aegir's Iceberg catalog was
  written to swap to it with zero code changes.
- The signals-360 repo (`wxs/signals`) is unrelated to signals-protocol
  despite the name; the protocol lives at `zndx/signals-protocol`.

## Ratified decisions (RH, 2026-08-03)

- `components/` for submodules (over gaius/atelier `external/`).
- secretspec (declaration) + SOPS/age (storage) — secretspec is a devenv
  first-class integration and sops is one of its providers.
- dbmate, mdbook at `docs/current/`, behave+pytest tier split: adopted.
- Port lattice claims: engine **50351**, pg 5566, qdrant 6365/6366,
  gateway 8391, vLLM 8300–8399. Adopters-table ratification in
  signals-protocol pending.
- Release hygiene: `bump-version` (mirrors pyproject / base.conf /
  `__init__` / zarf), `build-archive`.
- **SBOM assertion implemented now** in the closure gate (`just
  zarf-build` fails on `--skip-sbom` packages) — a deliberate raise over
  aegir (skips SBOMs) and cyberphy (generates, never asserts).
- Deferred: GAI:META/guru-code gaius-isms, tiered CI, worktree-role
  gating, cosign signing, OTel/prometheus (commented stanza in devenv.nix).

## Out of scope

Apache Kudu / Atlas / Ranger stay in the `signals` project; synth reaches
them only via signals-protocol federation.
