# Environment policy for synth — conftest gate on the materialized config.
#
# Input: build/config/synth.json (just resolve-config).
# Vocabulary (house standard): deny = blocking, warn = advisory; every
# message names its remediation. Mirrored in-process by bin/preflight.py.
package environment.synth

import rego.v1

engine_lattice_port := 50351

deny contains msg if {
	not input.synth.engine.grpc.port
	msg := "engine.grpc.port missing — run: just resolve-config (config/base.conf)"
}

deny contains msg if {
	port := input.synth.engine.grpc.port
	port < 1024
	msg := sprintf("engine.grpc.port %d below 1024 — fix config/base.conf", [port])
}

deny contains msg if {
	port := input.synth.engine.grpc.port
	port > 65535
	msg := sprintf("engine.grpc.port %d above 65535 — fix config/base.conf", [port])
}

warn contains msg if {
	port := input.synth.engine.grpc.port
	port != engine_lattice_port
	msg := sprintf(
		"engine.grpc.port %d deviates from the synth lattice claim %d — collisions likely on the shared host",
		[port, engine_lattice_port],
	)
}

deny contains msg if {
	not startswith(object.get(input.synth.db, "url", ""), "postgres")
	msg := "db.url must be postgres://… — see devenv.nix DATABASE_URL"
}

deny contains msg if {
	input.synth.qdrant.http_port == input.synth.qdrant.grpc_port
	msg := "qdrant http_port and grpc_port collide — fix config/base.conf"
}

warn contains msg if {
	input.synth.rustfs.access_key == "rustfsadmin"
	msg := "rustfs credentials are the rustfsadmin defaults — override via secretspec anywhere shared"
}
