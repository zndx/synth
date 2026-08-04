from behave import given, then

from synth.config import load_config


@given("the base configuration is loaded")
def step_load_config(context):
    # context.config is behave's own runner configuration — reserved.
    context.synth_config = load_config()


@then("the engine gRPC port is {port:d}")
def step_engine_port(context, port):
    assert context.synth_config.get("synth.engine.grpc.port") == port


@then("the qdrant HTTP and gRPC ports differ")
def step_qdrant_ports(context):
    assert context.synth_config.get("synth.qdrant.http_port") != context.synth_config.get(
        "synth.qdrant.grpc_port"
    )
