"""graft diff BASE HEAD  |  graft audit LOCKFILE"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

from . import __version__, render
from .cache import MemoryCache, SqliteCache, default_cache_path
from .lockfiles import LockfileError
from .osv import Osv
from .registry import Registry
from .review import review
from .sources import http_client

EXIT_FAIL = 1
EXIT_ERROR = 2
FAIL_LEVELS = {"block": {"block"}, "review": {"block", "review"}, "never": set()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="graft", description="Review what a lockfile change brings into your project."
    )
    parser.add_argument("--version", action="version", version=f"graft {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    diff = commands.add_parser("diff", help="review the change from one lockfile to another")
    diff.add_argument("base", type=Path, help="lockfile before the change")
    diff.add_argument("head", type=Path, help="lockfile after the change")
    audit = commands.add_parser("audit", help="check every package in one lockfile")
    audit.add_argument("head", type=Path, help="the lockfile")

    for sub in (diff, audit):
        sub.add_argument("--format", choices=("text", "markdown", "json"), default="text")
        sub.add_argument(
            "--fail-on",
            choices=tuple(FAIL_LEVELS),
            default="block",
            help="exit with status 1 when the verdict is at this level (default: block)",
        )
        sub.add_argument("--all", action="store_true", help="list routine changes too")
        sub.add_argument("--no-cache", action="store_true", help="don't read or write the cache")
    args = parser.parse_args(argv)

    try:
        head_text = args.head.read_text(encoding="utf-8")
        base_text = args.base.read_text(encoding="utf-8") if args.command == "diff" else None
    except OSError as exc:
        print(f"graft: {exc.strerror}: {exc.filename}", file=sys.stderr)
        return EXIT_ERROR

    try:
        report = asyncio.run(_run(args, head_text, base_text))
    except LockfileError as exc:
        print(f"graft: {exc}", file=sys.stderr)
        return EXIT_ERROR

    if args.format == "json":
        print(json.dumps(report, indent=2))
    elif args.format == "markdown":
        print(render.markdown(report), end="")
    else:
        print(render.text(report, show_all=args.all), end="")
    return EXIT_FAIL if report["verdict"] in FAIL_LEVELS[args.fail_on] else 0


async def _run(args: argparse.Namespace, head_text: str, base_text: str | None) -> dict:
    cache = MemoryCache() if args.no_cache else SqliteCache(default_cache_path())
    interactive = sys.stderr.isatty()

    def progress(phase: str, done: int, total: int) -> None:
        if interactive and phase == "registry" and total:
            print(f"\rReading the registry: {done}/{total}", end="", file=sys.stderr)
            if done == total:
                print(file=sys.stderr)

    try:
        async with http_client() as client:
            return await review(
                head_text,
                Registry(client, cache),
                Osv(client, cache),
                base_text=base_text,
                head_name=args.head.name,
                base_name=args.base.name if base_text else "",
                progress=progress,
            )
    finally:
        if isinstance(cache, SqliteCache):
            cache.close()


if __name__ == "__main__":
    sys.exit(main())
