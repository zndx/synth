# Synth

A zndx-constellation project: a federated gRPC engine with thin CLI, TUI,
and MCP clients, a keiretsu-themed web UI with ghostty terminal control,
and an airgap-ready Zarf deployment path.

Scope decisions (2026-08-03):

- Federation happens **only** via the signals-protocol
  (`zndx.engine.v1.Engine`); Apache Kudu, Atlas, and Ranger integration is
  deliberately deferred to the `signals` project.
- Submodules live under `components/` (ratified over the `external/`
  naming used by gaius/atelier): `oss-deluge`, `kvasir`,
  `signals-protocol`.
- Secrets are declared with secretspec and stored via SOPS/age.
- SBOM presence is asserted by the Zarf closure gate — a deliberate raise
  over the older repos.
