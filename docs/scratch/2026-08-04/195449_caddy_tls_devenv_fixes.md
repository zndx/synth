# Caddy TLS + devenv bring-up fixes (first full `devenv up -d`)

First complete bring-up of the synth stack under its own devenv daemon.
All six processes ready: postgres :5566, qdrant :6365/:6366, rustfs
:9000/:9001, synth-engine :50351 (native + zndx.engine.v1), gateway
:8391, caddy :8392. Gateway reports deluge connected (firmware 1.3.0).

## Two devenv.nix fixes were required for caddy

1. **`services.caddy.ca = null;`** — the devenv caddy module's default
   `ca` (Let's Encrypt) merges a second catch-all ACME automation policy
   into the adapted JSON alongside the `local_certs`/`tls internal`
   internal-CA policy. Caddy ≥2.8 hard-errors at load: "automation
   policy 1 is the second policy that acts as default/catch-all, but
   will never be used". The module documents `ca = null` as the
   off-switch.

2. **`auto_https disable_redirects`** (global block) — with a TLS site
   defined, caddy auto-binds :80 for HTTP→HTTPS redirects; unprivileged
   bind fails (`listen tcp :80: permission denied`) and crash-loops the
   process. LAN clients are pointed at https://host:8392 directly.

(Operator follow-up in the same session: bare `:8392` site left cert
issuance to on-demand SNI, which no-SNI IP-literal clients never
trigger — replaced with named hosts + `default_sni 192.168.1.55` so an
IP-SAN cert pre-mints at startup.)

## Bring-up gotchas (devenv 2.1)

- Use `devenv up -d` only. A foreground `devenv up` raced its own
  detached daemon into two process generations; two synth-engines
  shared :50351 via SO_REUSEPORT (gRPC default) with round-robin RPCs.
- Config changes need a full `devenv processes down` → `devenv up -d`
  (no per-process restart verb in 2.1; daemons linger after `down`).
- Cross-session advisory leases now at
  `/tmp/zndx-devenv-leases/<project>.owner.json` (zndx-gpu-leases
  schema) — take one before bouncing a stack your session doesn't own.
