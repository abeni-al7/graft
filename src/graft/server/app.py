"""POST /api/reviews streams progress, then the report, as newline-delimited JSON."""

import asyncio
import json
import logging
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from .. import __version__
from ..cache import Cache, MemoryCache
from ..lockfiles import LockfileError
from ..osv import Osv
from ..registry import Registry
from ..review import TooLarge, review
from ..sources import http_client
from .limits import RateLimit, Slots

log = logging.getLogger("graft")

MAX_FILE_BYTES = int(os.environ.get("MAX_FILE_MB", "10")) * 1024 * 1024
MAX_BODY_BYTES = 2 * MAX_FILE_BYTES + 64 * 1024
MAX_LOOKUPS = int(os.environ.get("MAX_LOOKUPS", "2500"))
REVIEW_SECONDS = float(os.environ.get("REVIEW_SECONDS", "150"))
# Render's proxy appends the address it saw to X-Forwarded-For, so the last entry is the one
# a client can't forge. Set to 0 when nothing sits in front of the server.
PROXY_HOPS = int(os.environ.get("TRUSTED_PROXY_HOPS", "1"))


def create_app(cache: Cache | None = None, transport=None) -> FastAPI:
    """transport replaces the network in tests."""
    state: dict[str, Any] = {}

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        chosen = cache
        url = os.environ.get("DATABASE_URL")
        if chosen is None and url:
            from .pgcache import PostgresCache

            chosen = PostgresCache(url)
            await chosen.open()
        state["cache"] = chosen or MemoryCache()
        async with http_client(transport) as client:
            state["registry"] = Registry(client, state["cache"])
            state["osv"] = Osv(client, state["cache"])
            yield
        if hasattr(state["cache"], "close"):
            await state["cache"].close()

    app = FastAPI(
        title="Graft",
        version=__version__,
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    origins = [o for o in os.environ.get("ALLOWED_ORIGINS", "").split(",") if o]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins or ["http://localhost:5173"],
        allow_methods=["GET", "POST"],
        allow_headers=["content-type"],
        max_age=3600,
    )
    limit = RateLimit(int(os.environ.get("REVIEWS_PER_HOUR", "30")))
    slots = Slots(size=int(os.environ.get("CONCURRENT_REVIEWS", "3")), queue=6)

    @app.middleware("http")
    async def headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["x-content-type-options"] = "nosniff"
        response.headers["referrer-policy"] = "no-referrer"
        response.headers["cache-control"] = "no-store"
        return response

    @app.get("/api/health")
    async def health() -> dict[str, Any]:
        return {"ok": True, "version": __version__, "cache": type(state["cache"]).__name__}

    @app.post("/api/reviews")
    async def create_review(request: Request):
        allowed, retry = limit.allow(client_address(request))
        if not allowed:
            return problem(
                429,
                "You've run a lot of reviews this hour. Try again later, or "
                "run the graft CLI, which has no limit.",
                {"retry-after": str(retry)},
            )
        body = await read_body(request)
        if isinstance(body, JSONResponse):
            return body
        head, base = body
        if slots.full():
            return problem(
                503,
                "Graft is busy with other reviews. Try again in a minute.",
                {"retry-after": "30"},
            )
        return StreamingResponse(
            stream_review(state, slots, head, base), media_type="application/x-ndjson"
        )

    return app


async def stream_review(state, slots: Slots, head: dict, base: dict | None):
    """Runs only once the client starts reading, so a slot is never held for a client that
    left before the response began."""
    queue: asyncio.Queue[dict | None] = asyncio.Queue()

    async def progress(phase: str, done: int, total: int) -> None:
        await queue.put({"type": "progress", "phase": phase, "done": done, "total": total})

    async def work() -> None:
        try:
            async with slots, asyncio.timeout(REVIEW_SECONDS):
                report = await review(
                    head["text"],
                    state["registry"],
                    state["osv"],
                    base_text=base["text"] if base else None,
                    head_name=head["name"],
                    base_name=base["name"] if base else "",
                    progress=progress,
                    max_lookups=MAX_LOOKUPS,
                )
            await queue.put({"type": "report", "report": report})
        except (LockfileError, TooLarge) as exc:
            await queue.put({"type": "error", "message": str(exc)})
        except TimeoutError:
            await queue.put(
                {
                    "type": "error",
                    "message": "The review took too long and was "
                    "stopped. Large audits run better in the graft CLI.",
                }
            )
        except Exception:
            log.exception("review failed")
            await queue.put({"type": "error", "message": "Something went wrong on the server."})
        finally:
            await queue.put(None)

    task = asyncio.create_task(work())
    try:
        while (event := await queue.get()) is not None:
            yield json.dumps(event, separators=(",", ":")) + "\n"
    finally:
        if not task.done():  # the client went away
            task.cancel()


async def read_body(request: Request) -> tuple[dict, dict | None] | JSONResponse:
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > MAX_BODY_BYTES:
        return too_big()
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > MAX_BODY_BYTES:
            return too_big()
        chunks.append(chunk)
    try:
        data = json.loads(b"".join(chunks))
        head = lockfile_field(data.get("head"))
        base = lockfile_field(data.get("base")) if data.get("base") is not None else None
    except (ValueError, AttributeError):
        return problem(
            400, "Send JSON with a 'head' lockfile ({name, text}) and an optional 'base'."
        )
    if head is None:
        return problem(400, "The 'head' lockfile is missing.")
    if any(len(f["text"].encode()) > MAX_FILE_BYTES for f in (head, base) if f):
        return too_big()
    return head, base


def lockfile_field(value: Any) -> dict | None:
    if value is None:
        return None
    if not isinstance(value, dict) or not isinstance(value.get("text"), str):
        raise ValueError("bad lockfile field")
    name = value.get("name") if isinstance(value.get("name"), str) else ""
    return {"text": value["text"], "name": name[:200]}


def too_big() -> JSONResponse:
    return problem(
        413,
        f"Each lockfile can be up to {MAX_FILE_BYTES // (1024 * 1024)} MB here. "
        "The graft CLI reads larger ones.",
    )


def problem(status: int, message: str, headers: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse({"error": message}, status_code=status, headers=headers)


def client_address(request: Request) -> str:
    forwarded = [
        p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p.strip()
    ]
    if PROXY_HOPS and len(forwarded) >= PROXY_HOPS:
        return forwarded[-PROXY_HOPS]
    return request.client.host if request.client else "unknown"


app = create_app()
