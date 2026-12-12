# 0009: The site opens on real example data; the incident example is a labelled fixture

## Context

The API runs on Render's free plan, which sleeps when idle and takes up to a minute to wake. A first visitor shouldn't see a spinner. The most persuasive example, a hijacked release, can't be shown with live data: npm removes malicious versions, so their metadata no longer exists.

## Decision

`examples/build.py` reviews three real lockfile changes (express 4.17 to 4.21, vite 6.0 to 7.1, zod 3.23 to 3.24) against the live registry and OSV and saves the reports with the website. The page opens on the express one, says it's real registry data and the date it was reviewed, and offers "Run again live".

The fourth example is a fixture: packages named `fixture-*` (none exist on npm) with invented registry data following the 2025 takeovers. It's labelled as a fixture wherever it appears, and it can't be run live. The same data backs a test in `tests/test_signals.py`.

## Consequences

- The first viewport shows the product working immediately, with real data.
- The examples age: advisories published after the build date won't appear until `examples/build.py` runs again. The date on the page makes that visible.
