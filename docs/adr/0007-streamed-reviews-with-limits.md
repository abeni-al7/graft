# 0007: Reviews stream progress and run inside fixed limits

## Context

A cold review of a large lockfile makes hundreds of registry requests and can take a minute. A request that hangs silently for a minute looks broken. The API also runs on one small instance that anyone can call.

## Decision

`POST /api/reviews` answers with newline-delimited JSON: progress events while the registry is read, then exactly one `report` or `error` event. The website shows "Reading the registry: 34 of 68 packages" with a real progress bar.

Limits, all set by environment variables:

| Limit | Default | Why |
|---|---|---|
| Lockfile size | 10 MB each | checked from Content-Length and again while reading |
| Registry lookups per review | 2,500 | a full audit of a huge monorepo belongs in the CLI |
| Review time | 150 s | then the review is cancelled |
| Reviews running at once | 3, with 6 waiting | beyond that, 503 with Retry-After |
| Reviews per client | 30 an hour | 429 with Retry-After |

The client address for the rate limit is the last entry in X-Forwarded-For, the one Render's proxy adds; earlier entries are whatever the client sent and can't be trusted.

The review only starts once the client starts reading the stream, and it's cancelled if the client disconnects, so an abandoned request never holds a slot.

## Consequences

- Errors that happen after the response has started (a bad lockfile, too many lookups) arrive as an `error` event with status 200. The client handles both forms.
- The rate limit is in memory, so it resets on deploy and isn't shared between instances. One instance is all this needs.
