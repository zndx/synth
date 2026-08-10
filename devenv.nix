{ pkgs, lib, config, inputs, ... }:

let
  # mc wrapper that configures a "local" alias against the RustFS service
  # using the runtime RUSTFS_* env vars. Ports are devenv-allocated, so a
  # hardcoded alias would race the other stacks on this host (vigil precedent).
  mc = pkgs.writeShellScriptBin "mc" ''
    set -euo pipefail

    CLIENT_DIR="''${RUSTFS_CLIENT_CONFIG_DIR:-$DEVENV_STATE/rustfs/mc}"
    mkdir -p "$CLIENT_DIR"

    ADDRESS="''${RUSTFS_ADDRESS:-127.0.0.1:9000}"
    ACCESS="''${RUSTFS_ACCESS_KEY:-rustfsadmin}"
    SECRET="''${RUSTFS_SECRET_KEY:-rustfsadmin}"

    ${pkgs.minio-client}/bin/mc --config-dir "$CLIENT_DIR" \
      alias set local "http://$ADDRESS" "$ACCESS" "$SECRET" \
      --api S3v4 --path auto >/dev/null 2>&1 || true

    exec ${pkgs.minio-client}/bin/mc --config-dir "$CLIENT_DIR" "$@"
  '';

  # Buckets created under RUSTFS_DATA_DIR before the rustfs process starts.
  rustfsBuckets = [
    # "synth-artifacts"
  ];

  # builtins.getEnv, not config.env.RUSTFS_DATA_DIR: extraEnvironment merges
  # into config.env, so reading config.env while defining it would recurse.
  rustfsDataDir =
    let v = builtins.getEnv "RUSTFS_DATA_DIR";
    in if v != "" then v else "/raid/build/synth/data";
in
{
  overlays = [
    (final: prev: {
      rustfs = inputs.rustfs.packages.${prev.stdenv.system}.default;
      # From the pinned input (see devenv.yaml) — rolling's 1.18.2 doesn't build.
      qdrant = inputs.nixpkgs-qdrant.legacyPackages.${prev.stdenv.system}.qdrant;
    })
  ];

  dotenv.enable = true;

  # numpy/scipy uv wheels need zlib at runtime; host libstdc++ is fine
  # (do NOT add stdenv.cc.cc.lib — leaks Nix libstdc++ onto host ELFs).
  env.LD_LIBRARY_PATH = lib.makeLibraryPath [ pkgs.zlib ];

  packages = with pkgs; [
    git
    gh
    jq
    just
    # docs
    mdbook
    mdbook-d2
    d2
    # db
    dbmate
    # grpc / proto
    grpcurl
    protobuf
    # policy / deploy
    conftest
    zarf
    opentofu
    ansible
    # secrets
    sops
    age
    # scientific python wheels (numpy C extensions)
    zlib
    # object store
    mc      # wrapped "local" alias bound to RUSTFS_* at runtime (see above)
    rustfs  # the binary from the overlay
  ];

  languages.python = {
    enable = true;
    package = pkgs.python312;
    venv.enable = true;
    uv.enable = true;
    uv.sync.enable = true;
  };

  languages.javascript = {
    enable = true;
    package = pkgs.nodejs_22;
    pnpm.enable = true;
  };

  # TLS front for the LAN clients (iPad getUserMedia needs a secure
  # context; WebKit, no exceptions). caddy internal CA; clients trust
  # the root cert once per device. :8392 tls -> gateway :8391.
  services.caddy = {
    enable = true;
    # No ACME issuer: the module's default `ca` (Let's Encrypt) injects a
    # second catch-all TLS automation policy alongside local_certs, which
    # caddy rejects at load ("automation policy … will never be used").
    ca = null;
    config = ''
      {
        local_certs
        # No :80 redirect listener — unprivileged port bind fails, and LAN
        # clients are pointed at https://host:8392 directly.
        auto_https disable_redirects
        # Browsers hitting the raw IP send no SNI (RFC 6066 forbids IP
        # literals there); without this, cert selection fails with a bare
        # "tls internal error" alert. Names the IP-SAN cert below.
        default_sni 192.168.1.55
      }
      # Host-less ":8392" left certs to on-demand SNI issuance, which
      # no-SNI IP clients can never trigger. Named hosts pre-mint certs
      # at startup — including an IP-SAN cert for the LAN address.
      localhost:8392, 127.0.0.1:8392, 192.168.1.55:8392, tinybox:8392, tinybox.lan:8392 {
        tls internal
        reverse_proxy 127.0.0.1:8391
      }
    '';
  };

  # Postgres port lattice on the shared host:
  #   cyberphy 5438 · gaius 5444 · signals 5455 · atelier 5533 · aegir 5555 · synth 5566
  services.postgres = {
    enable = true;
    package = pkgs.postgresql_16;
    port = 5566;
    listen_addresses = "127.0.0.1";
    initialDatabases = [ { name = "synth"; } ];
    extensions = extensions: [ extensions.pgvector ];
  };

  # Single-node single-disk RustFS as the MinIO replacement (vigil precedent).
  # Always prefer the runtime RUSTFS_* env vars over hardcoded ports — devenv
  # allocates the first free port at/above 9000/9001.
  # 127.0.0.1 until cross-host access is actually needed (vigil binds 0.0.0.0).
  services.rustfs = {
    enable = true;
    package = pkgs.rustfs;
    bind = "127.0.0.1";
    # Default credentials — override via RUSTFS_ACCESS_KEY / RUSTFS_SECRET_KEY
    # (declared in secretspec.toml) in any shared or non-trivial environment.
    accessKey = "rustfsadmin";
    secretKey = "rustfsadmin";
    extraEnvironment = {
      RUSTFS_DATA_DIR = rustfsDataDir;
    };
  };

  env.RUSTFS_CLIENT_CONFIG_DIR = config.env.DEVENV_STATE + "/rustfs/mc";
  env.RUSTFS_DATA_DIR = rustfsDataDir;

  # dbmate + the ${?DATABASE_URL} capture in config/base.conf.
  env.DATABASE_URL = "postgres://127.0.0.1:5566/synth?sslmode=disable";

  # Qdrant as a plain process with a readiness probe — the house norm
  # (gaius, atelier); it is not a devenv service.
  # Port lattice: atelier 6333/6334 · gaius 6339/6340 · aegir 6355/6356 · synth 6365/6366
  processes.qdrant = {
    exec = ''
      export QDRANT__SERVICE__HTTP_PORT=6365
      export QDRANT__SERVICE__GRPC_PORT=6366
      export QDRANT__STORAGE__STORAGE_PATH="$DEVENV_STATE/qdrant/storage"
      export QDRANT__STORAGE__SNAPSHOTS_PATH="$DEVENV_STATE/qdrant/snapshots"
      exec ${pkgs.qdrant}/bin/qdrant
    '';
    process-compose = {
      readiness_probe = {
        http_get = {
          host = "127.0.0.1";
          port = 6365;
          path = "/healthz";
        };
        initial_delay_seconds = 2;
        period_seconds = 5;
      };
    };
  };

  # Engine first, gateway after it reports healthy. The engine needs the
  # audio group for /dev/snd rawmidi. `devenv up -d` daemonization resets
  # the primary gid to the passwd default, and any shell predating the
  # 2026-08-04 usermod lacks audio in its supplementary set — so the
  # process wraps itself in sg (setgid-root; works from any ancestry as
  # long as rch is a DB member of audio) rather than trusting the caller.
  # /usr/bin/sg absolute: the host's setgid shadow-utils binary — a nix
  # copy couldn't be setgid, and the devenv PATH may not reach /usr/bin.
  processes.synth-engine.exec = "/usr/bin/sg audio -c 'exec uv run synth-engine'";
  processes.gateway = {
    exec = "uv run synth-gateway";
    process-compose = {
      depends_on.synth-engine.condition = "process_started";
      readiness_probe = {
        http_get = { host = "127.0.0.1"; port = 8391; path = "/api/status"; };
        initial_delay_seconds = 2;
        period_seconds = 5;
      };
    };
  };

  # OTel collector + prometheus are house-standard (gaius/aegir/cyberphy)
  # but not yet ratified for synth — enable when the engine emits telemetry.
  # services.opentelemetry-collector.enable = true;
  # services.prometheus.enable = true;

  tasks."devenv:rustfs:buckets" = {
    exec = lib.concatStringsSep "\n" (
      map (b: ''mkdir -p "${rustfsDataDir}/${b}"'') rustfsBuckets
    );
    before = [ "devenv:processes:rustfs" ];
  };

  enterShell = ''
    echo "synth · engine :50351 · pg :5566 · qdrant :6365/:6366 · rustfs :9000+ (see RUSTFS_ADDRESS)"
    echo "ritual: just resolve-config && just preflight && just policy"
  '';

  enterTest = ''
    just resolve-config
    just preflight
    uv run pytest -q
  '';

  # See full reference at https://devenv.sh/reference/options/
}
