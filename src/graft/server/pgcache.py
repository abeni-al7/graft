"""The cache on Postgres (Neon in production). One table of small JSON documents."""

import contextlib
import json
from typing import Any

from psycopg import errors
from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool

SCHEMA = """
create table if not exists graft_cache (
    kind text not null,
    key text not null,
    fetched_at timestamptz not null default now(),
    value jsonb not null,
    primary key (kind, key)
)
"""
KEEP_DAYS = 14


def _json(value: Any) -> Jsonb:
    return Jsonb(value, dumps=lambda v: json.dumps(v, separators=(",", ":")))


class PostgresCache:
    def __init__(self, url: str) -> None:
        # prepare_threshold=None: Neon's pooled endpoint runs PgBouncer in transaction mode,
        # which can't keep server-side prepared statements.
        self._pool = AsyncConnectionPool(
            url,
            min_size=1,
            max_size=8,
            open=False,
            kwargs={"prepare_threshold": None, "autocommit": True},
        )

    async def open(self) -> None:
        await self._pool.open(wait=True, timeout=30)
        async with self._pool.connection() as conn:
            # In production the table is created once by the database owner and the API's
            # role can only read and write rows (docs/adr/0005).
            with contextlib.suppress(errors.InsufficientPrivilege):
                await conn.execute(SCHEMA)
            await conn.execute(
                "delete from graft_cache where fetched_at < now() - make_interval(days => %s)",
                (KEEP_DAYS,),
            )

    async def close(self) -> None:
        await self._pool.close()

    async def get(self, kind: str, key: str, max_age: float) -> Any | None:
        async with self._pool.connection() as conn:
            cursor = await conn.execute(
                "select value from graft_cache where kind = %s and key = %s"
                " and fetched_at > now() - make_interval(secs => %s)",
                (kind, key, max_age),
            )
            row = await cursor.fetchone()
        return row[0] if row else None

    async def get_many(self, kind: str, keys: list[str], max_age: float) -> dict[str, Any]:
        if not keys:
            return {}
        async with self._pool.connection() as conn:
            cursor = await conn.execute(
                "select key, value from graft_cache where kind = %s and key = any(%s)"
                " and fetched_at > now() - make_interval(secs => %s)",
                (kind, keys, max_age),
            )
            rows = await cursor.fetchall()
        return dict(rows)

    async def put(self, kind: str, key: str, value: Any) -> None:
        async with self._pool.connection() as conn:
            await conn.execute(
                "insert into graft_cache (kind, key, value) values (%s, %s, %s)"
                " on conflict (kind, key) do update set value = excluded.value, fetched_at = now()",
                (kind, key, _json(value)),
            )

    async def put_many(self, kind: str, items: dict[str, Any]) -> None:
        if not items:
            return
        async with self._pool.connection() as conn, conn.cursor() as cursor:
            await cursor.executemany(
                "insert into graft_cache (kind, key, value) values (%s, %s, %s)"
                " on conflict (kind, key) do update set value = excluded.value, fetched_at = now()",
                [(kind, key, _json(value)) for key, value in items.items()],
            )
