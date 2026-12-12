# 0005: One cache interface: memory, SQLite, Postgres

## Context

Without a cache, every review downloads every registry document again. The CLI runs on laptops and CI runners; the API runs on a free Render instance whose disk is wiped on every deploy.

## Decision

`graft.cache.Cache` has four methods (`get`, `get_many`, `put`, `put_many`) storing small JSON values by kind and key with a fetch time. Three stores implement it:

- `MemoryCache`, bounded and least-recently-used first, for tests and as the API's fallback.
- `SqliteCache` in `~/.cache/graft/` for the CLI.
- `PostgresCache` for the API, a single `graft_cache` table on Neon. It uses the pooled connection string with prepared statements off (Neon's pooler runs PgBouncer in transaction mode) and deletes rows older than 14 days at startup.

The batch methods exist because an audit of 1,000 packages would otherwise make 1,000 sequential round trips to Postgres for OSV results.

Ages: registry summaries 24 hours, OSV results per version 6 hours, advisory details 24 hours.

## Consequences

- A warm review of the express example takes 0.06 seconds against 4.9 seconds cold.
- Neon holds only public data (registry summaries and advisories), so losing it costs only speed.
- The database role needs only `create`, `select`, `insert`, `update` and `delete` on its own table.
