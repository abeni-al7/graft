import asyncio
import io
import json
from datetime import UTC, datetime

import httpx
import pytest

from graft.cache import MemoryCache
from graft.osv import Osv
from graft.registry import Registry, RegistryError, package_url, reduce_document
from graft.review import review

from .fakes import document, handler

NOW = datetime(2026, 3, 1, 12, tzinfo=UTC)


def run(coro):
    return asyncio.run(coro)


async def do_review(fixture_text, calls, base="npm-base.json", head="npm-head.json", cache=None):
    cache = cache or MemoryCache()
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler(calls))) as client:
        return await review(
            fixture_text(head),
            Registry(client, cache),
            Osv(client, cache),
            base_text=fixture_text(base) if base else None,
            now=NOW,
        )


def test_review_end_to_end(fixture_text):
    calls: list[str] = []
    report = run(do_review(fixture_text, calls))
    assert report["verdict"] == "block"
    by_name = {c["name"]: c for c in report["changes"]}
    color = by_name["color-fmt"]
    assert color["level"] == "block"  # brand new, hours old, runs a script on install
    assert color["path"] == ["router", "color-fmt"]
    assert by_name["router"]["fixed_advisories"][0]["id"] == "GHSA-r1"
    assert by_name["internal-ui"]["cells"]["origin"] == "fired"
    # Private and git packages are never looked up on the public registry.
    assert not any("internal-ui" in call for call in calls)
    assert report["changes"][0]["level"] == "block"  # worst first


def test_cache_saves_the_second_lookup(fixture_text):
    cache = MemoryCache()
    first: list[str] = []
    second: list[str] = []
    run(do_review(fixture_text, first, cache=cache))
    run(do_review(fixture_text, second, cache=cache))
    assert any("registry.npmjs.org" in c for c in first)
    assert not any("registry.npmjs.org" in c for c in second)
    assert not any("vulns" in c for c in second)


def test_reduce_keeps_names_and_drops_emails_and_readmes():
    raw = json.dumps(document("router")).encode()
    summary = reduce_document("router", io.BytesIO(raw))
    assert summary["maintainers"] == ["alice"]
    assert summary["versions"]["1.1.0"]["publisher"] == "alice"
    assert summary["versions"]["1.1.0"]["scripts"] == {}  # only install scripts are kept
    assert "example.com" not in json.dumps(summary)
    assert len(json.dumps(summary)) < len(raw) / 4


@pytest.mark.parametrize("name", ["../etc/passwd", "a b", "http://evil", "@scope/../x", ""])
def test_invalid_names_never_reach_a_url(name):
    with pytest.raises(RegistryError):
        package_url(name)


def test_scoped_name_url():
    assert package_url("@babel/core") == "https://registry.npmjs.org/@babel%2Fcore"


def test_unknown_package_is_reported_not_raised(fixture_text):
    calls: list[str] = []
    report = run(do_review(fixture_text, calls, base=None, head="pnpm-v6.yaml"))
    assert report["mode"] == "audit"
    assert {c["signals"][0]["title"] for c in report["changes"]} == {"Not on the public registry"}


def test_pack_round_trips():
    from graft.registry import pack, unpack

    summary = reduce_document("router", io.BytesIO(json.dumps(document("router")).encode()))
    summary["versions"]["1.1.0"].update(trusted=True, scripts={"install": "node-gyp rebuild"})
    assert unpack(json.loads(json.dumps(pack(summary)))) == summary


def test_fixed_versions_are_listed_once():
    from graft.osv import reduce_advisory

    ranges = [{"type": "SEMVER", "events": [{"introduced": "0"}, {"fixed": "5.4.21"}]}]
    data = {
        "id": "GHSA-x",
        "affected": [{"package": {"ecosystem": "npm", "name": "vite"}, "ranges": ranges}] * 3,
    }
    assert reduce_advisory(data)["fixed"] == {"vite": ["5.4.21"]}
