set shell := ["bash", "-euo", "pipefail", "-c"]

# ─── default ────────────────────────────────────────────────────────────────

default:
    @just --list

# ─── config (HOCON single source of truth) ──────────────────────────────────

# Materialize config/base.conf -> build/config/synth.{env,json}
resolve-config:
    uv run bin/resolve-config.py

# Validate resolved config (deny/warn); mirrors policy/environment/synth.rego
preflight: resolve-config
    uv run bin/preflight.py

# Conftest gate on the materialized config
policy: resolve-config
    conftest test build/config/synth.json --policy policy/environment/ --all-namespaces

show-config: resolve-config
    jq . build/config/synth.json

# ─── dev ────────────────────────────────────────────────────────────────────

sync:
    uv sync

# Proto change ritual: edit .proto -> just proto -> implement servicer -> commit generated/
# Compiles the native surface AND the vendored federation face; the sed
# lines are the gaius absolute->package import ritual.
proto:
    mkdir -p src/synth/engine/generated
    touch src/synth/engine/generated/__init__.py
    uv run python -m grpc_tools.protoc \
        -I src/synth/engine/proto \
        --python_out=src/synth/engine/generated \
        --pyi_out=src/synth/engine/generated \
        --grpc_python_out=src/synth/engine/generated \
        src/synth/engine/proto/synth_engine.proto
    uv run python -m grpc_tools.protoc \
        -I components/signals-protocol/proto \
        --python_out=src/synth/engine/generated \
        --pyi_out=src/synth/engine/generated \
        --grpc_python_out=src/synth/engine/generated \
        components/signals-protocol/proto/zndx/engine/v1/engine.proto
    touch src/synth/engine/generated/zndx/__init__.py \
          src/synth/engine/generated/zndx/engine/__init__.py \
          src/synth/engine/generated/zndx/engine/v1/__init__.py
    sed -i 's/^import synth_engine_pb2/from . import synth_engine_pb2/' \
        src/synth/engine/generated/synth_engine_pb2_grpc.py
    sed -i 's/^from zndx.engine.v1 import/from synth.engine.generated.zndx.engine.v1 import/' \
        src/synth/engine/generated/zndx/engine/v1/engine_pb2_grpc.py

# ─── db (dbmate; DATABASE_URL from devenv) ──────────────────────────────────

migrate:
    dbmate --migrations-dir db/migrations up

migrate-status:
    dbmate --migrations-dir db/migrations status

migrate-new name:
    dbmate --migrations-dir db/migrations new {{name}}

# ─── tests ──────────────────────────────────────────────────────────────────

test:
    uv run pytest -q

# Tier-0 is hermetic; tier-1 needs devenv services (SYNTH_BDD_TIER1=1)
behave *args:
    uv run behave {{args}}

# ─── docs ───────────────────────────────────────────────────────────────────

docs-build:
    mdbook build docs/current

docs-serve:
    mdbook serve docs/current --port 3351

# ─── release hygiene ────────────────────────────────────────────────────────

# Bump the version everywhere it is mirrored (pyproject.toml, config/base.conf, zarf)
bump-version version:
    python3 bin/bump_version.py {{version}}

# Source tarball of HEAD. NOTE: git archive excludes submodules; a
# self-contained offline archive (atelier build-archive) is a follow-up.
build-archive:
    mkdir -p build
    ver=$(uv run python -c "import tomllib;print(tomllib.load(open('pyproject.toml','rb'))['project']['version'])") && \
    git archive --format=tar.gz --prefix="synth-$ver/" -o "build/synth-$ver.tar.gz" HEAD && \
    echo "build/synth-$ver.tar.gz"

# ─── zarf (airgap) ──────────────────────────────────────────────────────────

# Build the airgap package. SBOMs are REQUIRED — never --skip-sbom; the
# closure gate asserts them (house law: CLOSURE fails at build, not deploy).
zarf-build:
    cd zarf && zarf package create . --confirm
    just closure-check

closure-check:
    python3 zarf/scripts/check-closure.py
