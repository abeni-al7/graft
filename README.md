# Graft

Graft reviews a lockfile change before you merge it. It lists what the change brings into your project and why each new package is there. Then it checks every new version against the npm registry and OSV for the evidence that came before real npm account takeovers.

Dependency pull requests are the least-read code in most repositories: thousands of lines of hashes, merged when CI goes green. The worst npm incidents came in through exactly that kind of pull request. Event-stream, ua-parser-js, and the nx and Shai-Hulud releases in 2025 were all visible in public metadata before anyone ran them. A version was published by an account that had never released the package. Or it had lost the provenance its previous release had. Or it added an install script, or it was only a few hours old. `npm audit` checks none of this, because no advisory exists yet.

**Try it:** [graft-lockfiles.vercel.app](https://graft-lockfiles.vercel.app). Paste a GitHub pull request link, drop two lockfiles, or open an example.

![Graft: changed packages as labels with a fixed column of warning stickers, the evidence for the selected one on the right](docs/media/graft-demo.gif)

[Full-quality demo video (mp4)](docs/media/graft-demo.mp4)

## What it checks

Each new version is compared with the version it replaces:

| Sticker | Fires when |
|---|---|
| Advisory | OSV lists an advisory the old version didn't have. A malicious report or a critical advisory blocks. |
| Script | The version runs a `preinstall`, `install` or `postinstall` script that the old version didn't. |
| Publisher | It's the first release of this package by the account that published it. |
| Provenance | The old version was built by CI with signed provenance or trusted publishing, and this one wasn't. |
| Age | The version is under 72 hours old, or the package is under 30 days old. |
| Origin | It doesn't come from the public registry, has no integrity hash, or has been removed from the registry. |

Any one of these means "needs a look". Specific pairs block, because together they're the shape of a hijacked release: for example, provenance dropped plus a new install script. [ADR 0002](docs/adr/0002-compare-with-the-replaced-version.md) explains the rules and why a big routine upgrade stays quiet.

Graft also shows the chain of dependencies that pulls each new package in, the facts side by side with the old version, the advisories a change fixes, and an `npm diff` command for reading the code change. The review comment tab gives a Markdown table for the pull request. With your own Gemini key, it also drafts a written review that is checked against what Graft actually found.

## In CI

```sh
uvx --from 'git+https://github.com/abeni-al7/cool-proj#subdirectory=projects/graft' graft \
  diff base/package-lock.json package-lock.json --fail-on block --format markdown
```

```
### Graft: block

2 versions should be held back until someone has checked them. 1 added, 4 upgraded.

| | Package | Change | Why it's here | What to check |
|---|---|---|---|---|
| ✖ | `fixture-env-loader` | 0.0.1 (new) | `fixture-logger` | **Matches the pattern of a hijacked release: a version only hours old that runs a new install script.**<br>Runs a script when installed<br>Package created 40 hours ago |
| ✖ | `fixture-logger` | 2.3.0 → 2.3.1 | direct dependency | **Matches the pattern of a hijacked release: provenance dropped and a new install script; a version only hours old that runs a new install script.**<br>New install script<br>Provenance dropped<br>Published 5 hours ago |
```

(That output is from the labelled fixture in `examples/hijacked-release`, whose packages don't exist.)

The exit status is 1 when the verdict reaches `--fail-on` (`block`, `review` or `never`), and 2 when a lockfile can't be read. `graft audit package-lock.json` checks every package in one lockfile. Results are cached in `~/.cache/graft`.

## Run it locally

Needs Python 3.13+ with [uv](https://docs.astral.sh/uv/), and Node 22 for the website.

```sh
uv sync --all-extras
uv run graft diff examples/express-upgrade/base.package-lock.json examples/express-upgrade/head.package-lock.json

uv run uvicorn graft.server.app:app --port 8790     # the API, with an in-memory cache
cd web && npm install && npm run dev                 # http://localhost:5173, proxies /api to 8790
```

Set `DATABASE_URL` to a Postgres connection string to cache in Postgres instead.

## How it's built

| Part | Stack | Where |
|---|---|---|
| Analysis and CLI | Python 3.14, httpx, ijson, PyYAML | `src/graft` |
| API | FastAPI, streaming NDJSON, psycopg pool | `src/graft/server`, Docker on Render |
| Cache | Postgres on Neon (API), SQLite (CLI) | `graft_cache` table |
| Website | React 19, Vite, TypeScript | `web`, static on Vercel |

[docs/SPEC.md](docs/SPEC.md) is the spec. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/adr](docs/adr) cover how it fits together and the decisions worth questioning: streaming multi-megabyte registry documents, never looking up private package names, fetching pull requests from the browser, and keeping a language model to the facts.

## Tests

```sh
uv run pytest            # parsers, diff, signals, registry reduction, OSV, API limits (fake network)
cd web && npm test       # comment table, PR links, the Gemini claim check
```
