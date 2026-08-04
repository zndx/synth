# db/

dbmate migrations (house standard). `DATABASE_URL` comes from devenv
(`postgres://127.0.0.1:5566/synth?sslmode=disable`).

- `just migrate-new <name>` — create a migration
- `just migrate` — apply (dbmate writes `db/schema.sql`; commit it)
- `just migrate-status`
