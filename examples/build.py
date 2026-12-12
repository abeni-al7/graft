"""Build the example reviews the website shows on first load.

    uv run python examples/build.py

The three real examples are reviewed against the live registry and OSV, so their reports
carry the date they were built. The hijacked-release fixture runs against the made-up
registry in hijacked_registry.py.
"""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

import httpx

from graft.cache import MemoryCache
from graft.osv import Osv
from graft.registry import Registry
from graft.review import review
from graft.sources import http_client

HERE = Path(__file__).parent
OUT = HERE.parent / "web" / "src" / "examples"
sys.path.insert(0, str(HERE))
import hijacked_registry  # noqa: E402

EXAMPLES = [
    (
        "express-upgrade",
        "Express 4.17 to 4.21",
        "A year of patch releases in one pull request.",
        False,
    ),
    (
        "vite-major",
        "Vite 6.0 to 7.1",
        "A major version bump, the kind Dependabot opens weekly.",
        False,
    ),
    ("zod-patch", "Zod 3.23 to 3.24", "A one-package minor bump.", False),
    (
        "hijacked-release",
        "A hijacked release (fixture)",
        "Made-up packages following the pattern of the 2025 npm account takeovers.",
        True,
    ),
]


async def build_one(slug: str, title: str, about: str, fixture: bool, client: httpx.AsyncClient):
    base = (HERE / slug / "base.package-lock.json").read_text()
    head = (HERE / slug / "head.package-lock.json").read_text()
    cache = MemoryCache()
    now = datetime.fromisoformat(hijacked_registry.REVIEWED_AT) if fixture else None
    report = await review(
        head,
        Registry(client, cache),
        Osv(client, cache),
        base_text=base,
        head_name="package-lock.json",
        base_name="package-lock.json",
        now=now,
    )
    example = {
        "id": slug,
        "title": title,
        "about": about,
        "fixture": fixture,
        "base": {"name": "package-lock.json", "text": base},
        "head": {"name": "package-lock.json", "text": head},
        "report": report,
    }
    (OUT / f"{slug}.json").write_text(json.dumps(example, separators=(",", ":")))
    print(f"{slug}: {report['verdict']} ({report['headline']})")


async def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    async with (
        http_client() as live,
        httpx.AsyncClient(transport=hijacked_registry.transport()) as fake,
    ):
        for slug, title, about, fixture in EXAMPLES:
            await build_one(slug, title, about, fixture, fake if fixture else live)


if __name__ == "__main__":
    asyncio.run(main())
