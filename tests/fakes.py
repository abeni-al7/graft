"""A fake registry and OSV behind httpx.MockTransport, so review tests never touch the network."""

import json

import httpx

VERSIONS = {
    "router": {
        "1.0.0": ("2024-01-01T00:00:00.000Z", "alice", {}),
        "1.1.0": ("2025-05-01T00:00:00.000Z", "alice", {}),
    },
    "color-fmt": {"0.1.0": ("2026-02-28T22:00:00.000Z", "newcomer", {"postinstall": "node x.js"})},
    "left-pad": {"1.3.0": ("2018-04-01T00:00:00.000Z", "stevemao", {})},
}
CREATED = {"router": "2015-01-01T00:00:00.000Z", "color-fmt": "2026-02-28T22:00:00.000Z"}
ADVISORIES = {("router", "1.0.0"): ["GHSA-r1"]}


def document(name: str) -> dict:
    versions = VERSIONS[name]
    return {
        "name": name,
        "dist-tags": {"latest": max(versions)},
        "maintainers": [{"name": "alice", "email": "alice@example.com"}],
        "time": {
            "created": CREATED.get(name, "2015-01-01T00:00:00.000Z"),
            "modified": "2026-01-01T00:00:00.000Z",
            **{v: t for v, (t, _, _) in versions.items()},
        },
        "versions": {
            v: {
                "name": name,
                "version": v,
                "_npmUser": {"name": who, "email": "x@example.com"},
                "scripts": {"test": "jest", **scripts},
                "readme": "x" * 1000,
                "dist": {},
            }
            for v, (_, who, scripts) in versions.items()
        },
    }


def handler(calls: list[str]):
    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(f"{request.method} {request.url}")
        host, path = request.url.host, request.url.path
        if host == "registry.npmjs.org":
            name = path.lstrip("/").replace("%2F", "/")
            if name not in VERSIONS:
                return httpx.Response(404, json={"error": "Not found"})
            return httpx.Response(200, content=json.dumps(document(name)).encode())
        if host == "api.osv.dev" and path == "/v1/querybatch":
            queries = json.loads(request.content)["queries"]
            results = []
            for q in queries:
                ids = ADVISORIES.get((q["package"]["name"], q["version"]), [])
                results.append({"vulns": [{"id": i} for i in ids]} if ids else {})
            return httpx.Response(200, json={"results": results})
        if host == "api.osv.dev" and path.startswith("/v1/vulns/"):
            advisory_id = path.rsplit("/", 1)[1]
            return httpx.Response(
                200,
                json={
                    "id": advisory_id,
                    "summary": "Path traversal in router",
                    "aliases": ["CVE-1"],
                    "database_specific": {"severity": "HIGH"},
                    "affected": [
                        {
                            "package": {"ecosystem": "npm", "name": "router"},
                            "ranges": [
                                {
                                    "type": "SEMVER",
                                    "events": [{"introduced": "0"}, {"fixed": "1.1.0"}],
                                }
                            ],
                        }
                    ],
                },
            )
        return httpx.Response(599)

    return handle
