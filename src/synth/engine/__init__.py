"""synth engine — the gRPC daemon (the only place business logic lives).

Federation law (signals-protocol): serve() must register BOTH servicers on
one port —
  ``synth.engine.SynthEngine``  — native surface (proto/synth_engine.proto)
  ``zndx.engine.v1.Engine``     — shared federation face
                                  (components/signals-protocol)
gRPC method paths embed package+service, so native-only registration yields
UNIMPLEMENTED for wire-identical federated peers.
"""
from __future__ import annotations


def main() -> int:
    raise SystemExit("synth engine is not implemented yet — see src/synth/engine/proto/")
