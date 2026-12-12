# 0003: Stream registry documents and keep a packed summary

## Context

The registry serves one JSON document per package with every version's full package.json. react's is 7.2 MB; packages with long histories are larger. Graft needs about five fields per version. Loading a 7 MB document with `json.loads` takes around 70 MB of memory, and a review fetches up to twelve documents at once on a 512 MB server.

## Decision

The response is streamed to a spooled temporary file (in memory up to 4 MB, then on disk) and read with ijson, an incremental parser, one version at a time. Only publisher, publish time, provenance, trusted publishing, install scripts and deprecation are kept per version. Emails, readmes and everything else are dropped.

The cached form packs each version into a short list, `[time, publisher index, flags, extras]`, with publishers stored once. react goes from 7.2 MB to about 200 KB; most packages are a few kilobytes. The cache key includes a format number (`registry:2`), so changing the packed shape never reads old entries.

Documents over 96 MB are refused.

## Consequences

- Memory per lookup stays flat regardless of document size.
- Three passes over the file (time, versions, maintainers) cost about 0.2 seconds for react, which is less than the download.
- A summary is reused for 24 hours, but a lockfile asking for a version the summary doesn't have triggers a fresh fetch, so a release from an hour ago is never missed.
