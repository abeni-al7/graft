"""The HTTP client and lookups shared by the CLI and the server."""

import httpx

from . import __version__

USER_AGENT = f"graft/{__version__}"


def http_client(transport: httpx.AsyncBaseTransport | None = None) -> httpx.AsyncClient:
    # Redirects stay off: the only hosts Graft talks to are the registry and OSV, and a
    # redirect is the one way a response could point it somewhere else.
    return httpx.AsyncClient(
        timeout=httpx.Timeout(30.0, connect=10.0),
        headers={"user-agent": USER_AGENT},
        follow_redirects=False,
        limits=httpx.Limits(max_connections=24),
        transport=transport,
    )
