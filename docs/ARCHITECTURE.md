# Graft: architecture

Graft has three parts that share one analysis:

```
                 ┌───────────────────────── browser ─────────────────────────┐
 GitHub API ◀────┤ web (React)                                               │
 (PR files)      │  fetch PR lockfiles ─▶ POST /api/reviews ─▶ render report │
                 │  Gemini (user's key) ◀─ findings only                      │
                 └───────────────────────────────┬────────────────────────────┘
                                                 │ NDJSON: progress, then report
                 ┌───────────────── Render (Docker) ─────────────────┐
                 │ graft.server (FastAPI)                             │
                 │   rate limit, size limits, review slots            │
                 │   graft.review ───────────────┐                    │
                 └───────────────────────────────┼────────────────────┘
                                                 │
   CLI: graft diff / audit ──▶ graft.review ─────┤
                                                 ▼
          lockfiles ─▶ diff ─▶ registry + OSV ─▶ signals ─▶ report
                               │          │
                        registry.npmjs.org api.osv.dev
                               │          │
                        cache: SQLite (CLI) / Postgres on Neon (API)
```

## The pipeline

1. **Parse** (`graft/lockfiles/`). npm, pnpm and Yarn classic lockfiles become one `Lockfile`: packages keyed by name and version, edges to the exact versions each package depends on, and the project's direct dependencies. npm needs Node's lookup rules to resolve an edge (the nearest `node_modules/<name>` walking up); pnpm records exact versions; Yarn maps each `name@range` to a version.
2. **Compare** (`graft/diff.py`). For each package name, versions only in the head lockfile are new and versions only in the base are gone. A new version is paired with the removed version it most likely replaced, same major first, so an upgrade has a "before". Every new version also gets its shortest path from a direct dependency, which is the "why is this here" answer.
3. **Look up** (`graft/registry.py`, `graft/osv.py`). Registry documents are streamed and reduced to a few fields per version (publisher, publish time, provenance, install scripts, deprecation). OSV is queried in batches for the new versions and the versions they replace.
4. **Check** (`graft/signals.py`). Each new version is compared with the version it replaces. Single signals ask for a look; specific combinations block (ADR 0002).
5. **Report** (`graft/review.py`). Changes sorted worst first, a verdict, a one-sentence headline and counts. The same JSON drives the CLI's text and Markdown output and the website.

## Where things run

| Part | Runs on | Talks to |
|---|---|---|
| CLI | the user's machine or CI | registry.npmjs.org, api.osv.dev; SQLite cache in `~/.cache/graft` |
| API | Render, Docker, Frankfurt | registry.npmjs.org, api.osv.dev; Postgres cache on Neon |
| Web | Vercel, static | the API; api.github.com and raw.githubusercontent.com for pull request links; Gemini with the user's key |

## Trust boundaries

- The API accepts lockfile text from anyone. It never stores it, never logs it, and refuses bodies over 10 MB per file before parsing. YAML is parsed with the safe loader.
- The API only makes outbound requests to two fixed hosts, with redirects off. Package names are checked against npm's naming rules before they become part of a URL. Packages that resolve anywhere other than the public registry are never looked up, so private package names don't leak (ADR 0004).
- Registry data is untrusted too: every field is type-checked, strings are truncated, and emails are dropped while reducing.
- The Gemini key stays in the browser (ADR 0008). The GitHub requests also come from the browser, so the server holds no GitHub token (ADR 0006).

## Decisions

| ADR | Decision |
|---|---|
| [0001](adr/0001-one-python-core.md) | One Python package is the CLI and the API |
| [0002](adr/0002-compare-with-the-replaced-version.md) | Compare each new version with the one it replaces; combinations block |
| [0003](adr/0003-stream-and-reduce-registry-documents.md) | Stream registry documents and keep a packed summary |
| [0004](adr/0004-two-hosts-and-no-private-names.md) | Two outbound hosts, and private packages are never looked up |
| [0005](adr/0005-one-cache-interface-three-stores.md) | One cache interface: memory, SQLite, Postgres |
| [0006](adr/0006-pull-requests-fetched-in-the-browser.md) | Pull request lockfiles are fetched by the browser |
| [0007](adr/0007-streamed-reviews-with-limits.md) | Reviews stream progress and run inside fixed limits |
| [0008](adr/0008-gemini-restates-findings.md) | Gemini only restates findings, and the draft is checked |
| [0009](adr/0009-real-examples-and-a-labelled-fixture.md) | The site opens on real example data; the incident example is a labelled fixture |
| [0010](adr/0010-a-fixed-sticker-column.md) | Signals sit in a fixed sticker column |
