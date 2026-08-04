"""synth engine — the gRPC daemon (the only place business logic lives).

Federation law (signals-protocol): serve() registers BOTH the native
surface (synth.engine.*) and the shared face (zndx.engine.v1.Engine) on
one port — gRPC method paths embed package+service, so native-only
registration yields UNIMPLEMENTED for wire-identical federated peers.
"""
from __future__ import annotations


def main() -> None:
    from synth.engine.server import main as _main

    _main()
