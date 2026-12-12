"""Caches for registry summaries and advisories.

The CLI uses SQLite on disk, the hosted API uses Postgres (see graft.server.pgcache), and tests
use memory. All three store small JSON documents keyed by (kind, key) with a fetch time.
"""

import json
import sqlite3
import time
from collections import OrderedDict
from pathlib import Path
from typing import Any, Protocol


class Cache(Protocol):
    async def get(self, kind: str, key: str, max_age: float) -> Any | None: ...
    async def get_many(self, kind: str, keys: list[str], max_age: float) -> dict[str, Any]: ...
    async def put(self, kind: str, key: str, value: Any) -> None: ...
    async def put_many(self, kind: str, items: dict[str, Any]) -> None: ...


class MemoryCache:
    """Least recently used entries go first once max_items is reached."""

    def __init__(self, max_items: int = 20_000) -> None:
        self._items: OrderedDict[tuple[str, str], tuple[float, Any]] = OrderedDict()
        self._max = max_items

    async def get(self, kind: str, key: str, max_age: float) -> Any | None:
        item = self._items.get((kind, key))
        if item is None or time.time() - item[0] > max_age:
            return None
        self._items.move_to_end((kind, key))
        return item[1]

    async def get_many(self, kind: str, keys: list[str], max_age: float) -> dict[str, Any]:
        found = {key: await self.get(kind, key, max_age) for key in keys}
        return {key: value for key, value in found.items() if value is not None}

    async def put(self, kind: str, key: str, value: Any) -> None:
        self._items[(kind, key)] = (time.time(), value)
        self._items.move_to_end((kind, key))
        while len(self._items) > self._max:
            self._items.popitem(last=False)

    async def put_many(self, kind: str, items: dict[str, Any]) -> None:
        for key, value in items.items():
            await self.put(kind, key, value)


class SqliteCache:
    """One small file under the user's cache folder. Calls are quick, so they run inline."""

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path)
        self._db.execute(
            "create table if not exists cache ("
            " kind text not null, key text not null, fetched_at real not null,"
            " value text not null, primary key (kind, key))"
        )
        self._db.commit()

    async def get(self, kind: str, key: str, max_age: float) -> Any | None:
        row = self._db.execute(
            "select value from cache where kind = ? and key = ? and fetched_at > ?",
            (kind, key, time.time() - max_age),
        ).fetchone()
        return json.loads(row[0]) if row else None

    async def get_many(self, kind: str, keys: list[str], max_age: float) -> dict[str, Any]:
        found = {key: await self.get(kind, key, max_age) for key in keys}
        return {key: value for key, value in found.items() if value is not None}

    async def put(self, kind: str, key: str, value: Any) -> None:
        self._db.execute(
            "insert or replace into cache (kind, key, fetched_at, value) values (?, ?, ?, ?)",
            (kind, key, time.time(), json.dumps(value, separators=(",", ":"))),
        )
        self._db.commit()

    async def put_many(self, kind: str, items: dict[str, Any]) -> None:
        now = time.time()
        self._db.executemany(
            "insert or replace into cache (kind, key, fetched_at, value) values (?, ?, ?, ?)",
            [(kind, k, now, json.dumps(v, separators=(",", ":"))) for k, v in items.items()],
        )
        self._db.commit()

    def close(self) -> None:
        self._db.close()


def default_cache_path() -> Path:
    import os

    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "graft" / "cache.sqlite3"
