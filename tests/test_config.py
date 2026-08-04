from synth.config import load_config


def test_engine_port_is_the_lattice_claim():
    cfg = load_config()
    assert cfg.get("synth.engine.grpc.port") == 50351


def test_qdrant_ports_distinct():
    cfg = load_config()
    assert cfg.get("synth.qdrant.http_port") != cfg.get("synth.qdrant.grpc_port")


def test_version_mirrored():
    import synth

    cfg = load_config()
    assert cfg.get("synth.version") == synth.__version__
