# Product

<!-- impeccable:product-schema 1 -->

> Inferred from the owner's brief ("use the default choices"); no interview was run. Facts marked (inferred) are open to correction.

## Platform

web

## Stack

delegated: a Python package holds the whole analysis (lockfile parsers, diff, registry and OSV lookups, signals, verdict). The same package is the CLI and, through FastAPI, the hosted API, so the CLI and the website can never disagree. React + Vite frontend. Neon Postgres caches reduced registry metadata and advisories for the hosted API; the CLI caches in SQLite on disk.

## Users

Engineers reviewing dependency updates in pull requests, especially the weekly Dependabot and Renovate bumps that get merged on green CI. Platform and security engineers who want a CI gate for supply-chain signals without a commercial scanner. They know npm well; few have ever read who published a version or whether it had provenance. (inferred)

## Product Purpose

Graft reviews a lockfile change before it's merged. It lists what the change brings in and why, and checks every introduced version against the npm registry and OSV for the evidence that preceded real account-takeover attacks: a new install script, a different publisher, provenance that disappeared, a version only hours old, a known advisory. Success: a reviewer pastes a pull request link and knows within seconds whether the lockfile change is routine, needs a look, or should be blocked, and exactly which package and signal to look at.

## Positioning

`npm audit` only knows about advisories that already exist. Graft compares each new version with the version it replaces (publisher, provenance, install scripts, age), which is the evidence available in the hours before an advisory is written. It runs from a pull request link with no install and no account, and the same code runs in CI.

## Operating Context

Opened in a browser tab next to a pull request, often a bot's. The reviewer pastes the PR link, or drops two lockfiles. Results get pasted back into the PR as a comment. Also run in CI as `graft diff` with an exit code.

## Capabilities and Constraints

- npm package-lock v2/v3, pnpm-lock v9, Yarn classic.
- Lockfiles are analysed, never stored. Private packages are never looked up on the public registry.
- Metadata only; Graft never downloads package code.
- Gemini review comment uses the user's own key, sent from the browser.
- Public GitHub pull requests are fetched from the browser with GitHub's unauthenticated API (60 requests an hour per visitor).

## Evidence on Hand

No users or testimonials. Examples must use real packages and real registry data; the incident example is a fixture and must be labelled as one, because the malicious versions were removed from the registry.

## Product Principles

1. Lead with what changed and why it's there, then the evidence.
2. Every signal names the fact it comes from (publisher, timestamp, script) so a reviewer can check it.
3. A routine bump should look routine: quiet output when nothing is wrong.
4. Never fetch or run package code.

## Accessibility & Inclusion

WCAG 2.2 AA. Verdict and signal severity are never colour-only: text and shape carry them too. Full keyboard use.
