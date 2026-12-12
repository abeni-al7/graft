"""Per-client rate limit and a cap on reviews running at once."""

import asyncio
import time
from collections import deque


class RateLimit:
    """A sliding window per client: at most `per_hour` reviews in any hour."""

    def __init__(self, per_hour: int) -> None:
        self._per_hour = per_hour
        self._hits: dict[str, deque[float]] = {}

    def allow(self, client: str) -> tuple[bool, int]:
        """(allowed, seconds until the next slot frees up)."""
        now = time.monotonic()
        hits = self._hits.setdefault(client, deque())
        while hits and now - hits[0] > 3600:
            hits.popleft()
        if len(hits) >= self._per_hour:
            return False, int(3600 - (now - hits[0])) + 1
        hits.append(now)
        if len(self._hits) > 50_000:  # forget idle clients so memory stays bounded
            self._hits = {k: v for k, v in self._hits.items() if v and now - v[-1] < 3600}
        return True, 0


class Slots:
    """At most `size` reviews run at once and `queue` more wait; beyond that, refuse."""

    def __init__(self, size: int, queue: int) -> None:
        self._semaphore = asyncio.Semaphore(size)
        self._capacity = size + queue
        self._taken = 0

    def full(self) -> bool:
        return self._taken >= self._capacity

    async def __aenter__(self) -> None:
        self._taken += 1
        try:
            await self._semaphore.acquire()
        except BaseException:
            self._taken -= 1
            raise

    async def __aexit__(self, *exc: object) -> None:
        self._semaphore.release()
        self._taken -= 1
