"""Registry data for the hijacked-release fixture.

Every package name here starts with "fixture-" and none exists on npm. The pattern follows
the 2025 account takeovers: the maintainer's own account publishes a patch release that is no
longer built by CI with provenance, adds a postinstall script, and pulls in a package created
two days earlier. Those real versions were removed from the registry, so they can't be
replayed against live data.
"""

import json

import httpx

REVIEWED_AT = "2025-09-09T14:00:00+00:00"


def _v(time, publisher, provenance=False, trusted=False, scripts=None):
    user = {"name": publisher}
    if trusted:
        user["trustedPublisher"] = {"id": "github"}
    manifest = {"_npmUser": user, "dist": {}}
    if provenance:
        manifest["dist"]["attestations"] = {"provenance": {"predicateType": "slsa"}}
    if scripts:
        manifest["scripts"] = scripts
    return time, manifest


PACKAGES = {
    "fixture-logger": (
        "2019-03-02T10:00:00Z",
        ["mara-quill", "devon-ashe"],
        {
            "2.2.0": _v("2025-04-11T09:12:00Z", "GitHub Actions", provenance=True, trusted=True),
            "2.3.0": _v("2025-07-28T16:40:00Z", "GitHub Actions", provenance=True, trusted=True),
            "2.3.1": _v(
                "2025-09-09T08:03:00Z", "mara-quill", scripts={"postinstall": "node ./setup.mjs"}
            ),
            "1.9.0": _v("2023-01-05T12:00:00Z", "mara-quill"),
        },
    ),
    "fixture-env-loader": (
        "2025-09-07T21:15:00Z",
        ["mara-quill"],
        {
            "0.0.1": _v(
                "2025-09-07T21:15:00Z", "mara-quill", scripts={"preinstall": "node ./bundle.js"}
            ),
        },
    ),
    "fixture-color-util": (
        "2020-06-01T00:00:00Z",
        ["devon-ashe"],
        {
            "1.0.4": _v("2024-11-02T10:00:00Z", "devon-ashe"),
            "1.0.5": _v("2025-06-30T10:00:00Z", "devon-ashe"),
        },
    ),
    "fixture-date": (
        "2018-01-01T00:00:00Z",
        ["ines-park"],
        {
            "1.4.0": _v("2025-02-01T10:00:00Z", "GitHub Actions", provenance=True, trusted=True),
            "1.4.2": _v("2025-08-15T10:00:00Z", "GitHub Actions", provenance=True, trusted=True),
        },
    ),
    "fixture-http": (
        "2016-05-01T00:00:00Z",
        ["tomas-reyes", "ines-park"],
        {
            "5.1.0": _v("2025-03-03T10:00:00Z", "tomas-reyes"),
            "5.2.0": _v("2025-08-20T10:00:00Z", "ines-park"),
            "5.0.0": _v("2024-12-01T10:00:00Z", "ines-park"),
        },
    ),
}


def transport() -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.host == "registry.npmjs.org":
            name = request.url.path.lstrip("/")
            created, maintainers, versions = PACKAGES[name]
            doc = {
                "name": name,
                "dist-tags": {"latest": max(versions)},
                "maintainers": [{"name": m} for m in maintainers],
                "time": {"created": created, **{v: t for v, (t, _) in versions.items()}},
                "versions": {v: m for v, (_, m) in versions.items()},
            }
            return httpx.Response(200, content=json.dumps(doc).encode())
        if request.url.path == "/v1/querybatch":
            return httpx.Response(
                200, json={"results": [{} for _ in json.loads(request.content)["queries"]]}
            )
        return httpx.Response(404)

    return httpx.MockTransport(handle)
