# 0001: One Python package is the CLI and the API

## Context

Graft has to run in CI (a CLI) and behind a website. Lockstep, the previous project in this repo, ran its analysis in the browser because SQL never had to leave the page. Graft is different: the analysis needs hundreds of registry documents, some of them several megabytes, which a browser can't fetch efficiently, and the registry doesn't send the CORS headers needed for some of the lookups to be cached anywhere useful.

## Decision

The whole analysis lives in one Python package, `graft`. `graft.cli` calls `graft.review.review()` with a SQLite cache; `graft.server` calls the same function with a Postgres cache. The website parses nothing: it sends the lockfile text to the API and renders the JSON report.

## Consequences

- The CLI and the website can't disagree, because there is one implementation of every parser and check. The Markdown comment is the only thing written twice (Python for the CLI, TypeScript for the website) and a test pins the TypeScript output to the same table.
- Lockfile text crosses the network to the API. It's processed in memory and never stored or logged, which the site says.
- Python gives a fast incremental JSON parser (ijson with the yajl C backend) and a safe YAML loader with a C implementation, both of which matter for large documents.
