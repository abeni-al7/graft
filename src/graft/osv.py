"""Known advisories from OSV (osv.dev), which merges GitHub advisories, the OpenSSF malicious
package reports (MAL- ids) and others."""

import asyncio
from typing import Any

import httpx

from .cache import Cache
from .model import PackageKey

OSV_URL = "https://api.osv.dev/v1/"
BATCH = 1000
# Bump the version when the reduced form changes, so old cached copies are not served.
ADVISORY_KIND = "osv-advisory:2"
QUERY_MAX_AGE = 6 * 3600
ADVISORY_MAX_AGE = 24 * 3600
SEVERITIES = ("CRITICAL", "HIGH", "MODERATE", "LOW")


class OsvError(Exception):
    """OSV couldn't be read. The message is safe to show to users."""


class Osv:
    def __init__(self, client: httpx.AsyncClient, cache: Cache, concurrency: int = 8) -> None:
        self._client = client
        self._cache = cache
        self._limit = asyncio.Semaphore(concurrency)

    async def advisories(self, keys: list[PackageKey]) -> dict[PackageKey, list[dict[str, Any]]]:
        """Advisories that affect each name@version."""
        cached = await self._cache.get_many("osv-query", [str(k) for k in keys], QUERY_MAX_AGE)
        ids_by_key: dict[PackageKey, list[str]] = {
            k: cached[str(k)] for k in keys if str(k) in cached
        }
        unknown = [k for k in keys if str(k) not in cached]
        for start in range(0, len(unknown), BATCH):
            chunk = unknown[start : start + BATCH]
            found = await self._query(chunk)
            ids_by_key.update(zip(chunk, found, strict=True))
            await self._cache.put_many(
                "osv-query", {str(k): ids for k, ids in zip(chunk, found, strict=True)}
            )

        all_ids = sorted({i for ids in ids_by_key.values() for i in ids})
        details = await self._cache.get_many(ADVISORY_KIND, all_ids, ADVISORY_MAX_AGE)
        missing = [i for i in all_ids if i not in details]
        fetched = await asyncio.gather(*map(self._fetch_advisory, missing))
        details.update(zip(missing, fetched, strict=True))
        return {
            key: [_for_package(details[i], key.name) for i in ids if details[i] is not None]
            for key, ids in ids_by_key.items()
        }

    async def _query(self, keys: list[PackageKey]) -> list[list[str]]:
        queries = [
            {"package": {"name": k.name, "ecosystem": "npm"}, "version": k.version} for k in keys
        ]
        results: list[list[str]] = [[] for _ in keys]
        pending = list(range(len(keys)))
        tokens: dict[int, str] = {}
        while pending:
            body = {
                "queries": [
                    dict(queries[i], **({"page_token": tokens[i]} if i in tokens else {}))
                    for i in pending
                ]
            }
            try:
                response = await self._client.post(OSV_URL + "querybatch", json=body)
            except httpx.HTTPError as exc:
                raise OsvError("Couldn't reach OSV for advisories.") from exc
            if response.status_code != 200:
                raise OsvError(f"OSV answered {response.status_code}.")
            next_pending = []
            for index, result in zip(pending, response.json().get("results", []), strict=False):
                results[index].extend(v["id"] for v in result.get("vulns") or [])
                if result.get("next_page_token"):
                    tokens[index] = result["next_page_token"]
                    next_pending.append(index)
            pending = next_pending
        return results

    async def _fetch_advisory(self, advisory_id: str) -> dict[str, Any] | None:
        async with self._limit:
            try:
                response = await self._client.get(OSV_URL + "vulns/" + advisory_id)
            except httpx.HTTPError as exc:
                raise OsvError("Couldn't reach OSV for advisories.") from exc
        if response.status_code != 200:
            return None
        reduced = reduce_advisory(response.json())
        await self._cache.put(ADVISORY_KIND, advisory_id, reduced)
        return reduced


def reduce_advisory(data: dict[str, Any]) -> dict[str, Any]:
    advisory_id = str(data.get("id"))
    severity = str((data.get("database_specific") or {}).get("severity") or "").upper()
    fixed: dict[str, list[str]] = {}
    for affected in data.get("affected") or []:
        package = affected.get("package") or {}
        if package.get("ecosystem") != "npm":
            continue
        for version_range in affected.get("ranges") or []:
            for event in version_range.get("events") or []:
                versions = fixed.setdefault(package.get("name"), [])
                if "fixed" in event and str(event["fixed"]) not in versions:
                    versions.append(str(event["fixed"]))
    malicious = advisory_id.startswith("MAL-")
    return {
        "id": advisory_id,
        "aliases": [a for a in data.get("aliases") or [] if isinstance(a, str)][:5],
        "summary": str(data.get("summary") or data.get("details") or "")[:300],
        "severity": "MALICIOUS" if malicious else severity if severity in SEVERITIES else "UNRATED",
        "published": data.get("published"),
        "fixed": fixed,
        "url": f"https://osv.dev/vulnerability/{advisory_id}",
    }


def _for_package(advisory: dict[str, Any], name: str) -> dict[str, Any]:
    result = {k: v for k, v in advisory.items() if k != "fixed"}
    result["fixed"] = advisory["fixed"].get(name, [])
    return result
