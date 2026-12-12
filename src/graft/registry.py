"""npm registry metadata, reduced to the facts Graft checks.

A full registry document lists every version ever published with its whole package.json, so
popular packages run to several megabytes (react is over 7 MB). The document is streamed to a
temporary file and read with an incremental JSON parser, so memory stays flat however large it
is, and only a few fields per version are kept.
"""

import asyncio
import re
import tempfile
from typing import Any
from urllib.parse import quote

import httpx
import ijson

from .cache import Cache

REGISTRY_URL = "https://registry.npmjs.org/"
MAX_DOCUMENT_BYTES = 96 * 1024 * 1024
SUMMARY_MAX_AGE = 24 * 3600
INSTALL_SCRIPTS = ("preinstall", "install", "postinstall")
# Part of the cache key: bump it whenever the packed shape changes, so old entries are ignored.
CACHE_KIND = "registry:2"

# npm's naming rules, relaxed to allow the capital letters that old packages still have.
_NAME = re.compile(r"^(?:@[a-z0-9][a-z0-9._~-]*/)?[A-Za-z0-9_~-][A-Za-z0-9._~-]*$")


class RegistryError(Exception):
    """The registry couldn't be read for a package. The message is safe to show to users."""


def valid_name(name: str) -> bool:
    return len(name) <= 214 and _NAME.match(name) is not None


def package_url(name: str) -> str:
    if not valid_name(name):
        raise RegistryError(f"'{name}' isn't a valid npm package name.")
    return REGISTRY_URL + quote(name, safe="@")


class Registry:
    def __init__(self, client: httpx.AsyncClient, cache: Cache, concurrency: int = 12) -> None:
        self._client = client
        self._cache = cache
        self._limit = asyncio.Semaphore(concurrency)
        self._inflight: dict[str, asyncio.Task] = {}

    async def summary(self, name: str, needs: set[str] = frozenset()) -> dict[str, Any]:
        """The reduced document for a package, fetched again if it lacks any version in needs."""
        packed = await self._cache.get(CACHE_KIND, name, SUMMARY_MAX_AGE)
        cached = unpack(packed) if packed is not None else None
        if cached is not None and (cached.get("missing") or needs <= cached["versions"].keys()):
            return cached
        task = self._inflight.get(name)
        if task is None:
            task = asyncio.ensure_future(self._fetch(name))
            self._inflight[name] = task
            task.add_done_callback(lambda _: self._inflight.pop(name, None))
        return await task

    async def _fetch(self, name: str) -> dict[str, Any]:
        url = package_url(name)
        async with self._limit:
            with tempfile.SpooledTemporaryFile(max_size=4 * 1024 * 1024) as buffer:
                try:
                    async with self._client.stream("GET", url) as response:
                        if response.status_code == 404:
                            summary = {"name": name, "missing": True}
                            await self._cache.put(CACHE_KIND, name, pack(summary))
                            return summary
                        if response.status_code != 200:
                            raise RegistryError(
                                f"The registry answered {response.status_code} for {name}."
                            )
                        size = 0
                        async for chunk in response.aiter_bytes():
                            size += len(chunk)
                            if size > MAX_DOCUMENT_BYTES:
                                raise RegistryError(
                                    f"The registry document for {name} is too large."
                                )
                            buffer.write(chunk)
                except httpx.HTTPError as exc:
                    raise RegistryError(f"Couldn't reach the registry for {name}.") from exc
                buffer.seek(0)
                summary = await asyncio.to_thread(reduce_document, name, buffer)
        await self._cache.put(CACHE_KIND, name, pack(summary))
        return summary


def reduce_document(name: str, stream) -> dict[str, Any]:
    """Read a registry document from a binary file and keep only what the checks use."""
    times: dict[str, str] = {}
    versions: dict[str, dict[str, Any]] = {}
    maintainers: list[str] = []
    latest = None

    stream.seek(0)
    for key, value in ijson.kvitems(stream, "time"):
        if isinstance(value, str):
            times[key] = value
    stream.seek(0)
    for version, manifest in ijson.kvitems(stream, "versions"):
        versions[version] = _reduce_version(manifest)
    stream.seek(0)
    for item in ijson.items(stream, "maintainers.item"):
        if isinstance(item, dict) and item.get("name"):
            maintainers.append(str(item["name"]))  # names only: emails are never kept
    stream.seek(0)
    for tag, value in ijson.kvitems(stream, "dist-tags"):
        if tag == "latest":
            latest = value

    repository = None
    for version, info in versions.items():
        info["time"] = times.get(version)
        url = info.pop("repository")
        if version == latest:
            repository = url
    return {
        "name": name,
        "missing": False,
        "created": times.get("created"),
        "modified": times.get("modified"),
        "unpublished": "unpublished" in times,
        "latest": latest,
        "maintainers": maintainers,
        "repository": repository,
        "versions": versions,
    }


def _reduce_version(manifest: dict[str, Any]) -> dict[str, Any]:
    scripts = manifest.get("scripts") if isinstance(manifest.get("scripts"), dict) else {}
    install = {k: str(scripts[k])[:500] for k in INSTALL_SCRIPTS if k in scripts}
    user = manifest.get("_npmUser") if isinstance(manifest.get("_npmUser"), dict) else {}
    dist = manifest.get("dist") if isinstance(manifest.get("dist"), dict) else {}
    attestations = dist.get("attestations") if isinstance(dist.get("attestations"), dict) else {}
    deprecated = manifest.get("deprecated")
    repository = manifest.get("repository")
    if isinstance(repository, dict):
        repository = repository.get("url")
    return {
        "publisher": user.get("name"),
        "trusted": bool(user.get("trustedPublisher")),
        "provenance": bool(attestations.get("provenance")),
        "scripts": install,
        "deprecated": str(deprecated)[:300] if isinstance(deprecated, str) and deprecated else None,
        "repository": str(repository)[:300] if isinstance(repository, str) else None,
    }


# The cached form. Packages like react have thousands of versions (mostly canaries), so each
# version is stored as a short list instead of a dict: [time, publisher index, flags] plus
# scripts, deprecation and repository only when present. react packs to about 150 KB.
_TRUSTED, _PROVENANCE = 1, 2


def pack(summary: dict[str, Any]) -> dict[str, Any]:
    if summary.get("missing"):
        return summary
    publishers: list[str] = []
    index: dict[str, int] = {}
    versions = {}
    for version, info in summary["versions"].items():
        who = info.get("publisher")
        if who is not None and who not in index:
            index[who] = len(publishers)
            publishers.append(who)
        flags = (_TRUSTED if info.get("trusted") else 0) | (
            _PROVENANCE if info.get("provenance") else 0
        )
        row: list[Any] = [info.get("time"), index.get(who, -1), flags]
        extra = {k: info[k] for k in ("scripts", "deprecated") if info.get(k)}
        if extra:
            row.append(extra)
        versions[version] = row
    packed = {k: v for k, v in summary.items() if k != "versions"}
    packed["publishers"] = publishers
    packed["versions"] = versions
    return packed


def unpack(packed: dict[str, Any]) -> dict[str, Any]:
    if packed.get("missing"):
        return packed
    publishers = packed["publishers"]
    versions = {}
    for version, row in packed["versions"].items():
        extra = row[3] if len(row) > 3 else {}
        versions[version] = {
            "time": row[0],
            "publisher": publishers[row[1]] if row[1] >= 0 else None,
            "trusted": bool(row[2] & _TRUSTED),
            "provenance": bool(row[2] & _PROVENANCE),
            "scripts": extra.get("scripts", {}),
            "deprecated": extra.get("deprecated"),
        }
    summary = {k: v for k, v in packed.items() if k not in ("versions", "publishers")}
    summary["versions"] = versions
    return summary
