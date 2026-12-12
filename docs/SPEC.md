# Graft: spec

## Problem

A pull request that touches `package-lock.json` is the least reviewed change in most repositories. The diff is thousands of lines of hashes, so reviewers scroll past it, and CI only checks that the tests still pass. That is exactly where the large npm incidents of the last few years came in: a maintainer account was taken over and a new version was published with a `postinstall` script that stole tokens (event-stream, ua-parser-js, the nx and Shai-Hulud worms in 2025). In each case the evidence was public before anyone ran the code. The new version was published by a different account than the previous one, or it was no longer built by the project's CI with provenance, or it had an install script the previous version didn't have, or it was hours old.

`npm audit` doesn't look at any of this. It only reports known vulnerabilities, and only after an advisory exists.

## Who it's for

Engineers reviewing dependency updates, including the Dependabot and Renovate pull requests that pile up every week. Also the platform or security engineer who wants a gate in CI that fails on the signals above without buying a commercial scanner.

## What Graft does

1. **Compare two lockfiles.** Drop the lockfile from the base branch and from the pull request (or paste them). Graft lists what changed: packages added, removed, upgraded and downgraded. For each new package it shows the chain of dependencies that pulls it in, so "why is this here?" has an answer.
2. **Check what's new against the registry.** For every version that the change introduces, Graft reads the npm registry and flags:
   - an install script (`preinstall`, `install`, `postinstall`), and whether the previous version had one,
   - a different publisher than the version it replaces,
   - provenance or trusted publishing present on the old version but missing on the new one,
   - a version published less than 72 hours ago, or a package created less than 30 days ago,
   - a deprecated version,
   - a package resolved from somewhere other than the public registry, or missing an integrity hash.
3. **Known vulnerabilities.** Every introduced and removed version is checked against OSV. Graft reports advisories the change introduces and advisories it fixes, with severity and the first fixed version.
4. **Audit one lockfile.** With only one lockfile, everything counts as new, so the same checks become a full audit.
5. **Verdict.** Each change gets one line: what's risky about it and what a reviewer should check. The whole review gets a single verdict: nothing to look at, needs a look, or block.
6. **Review comment (optional, Gemini, your key).** Drafts a pull request comment from the findings. The draft only restates findings Graft computed; it can't add new ones.
7. **CI.** `graft diff base.json head.json --fail-on block` prints the review and exits non-zero. `--format markdown` prints a comment ready to post on the pull request.

## Requirements

- Lockfile formats: npm `package-lock.json` versions 2 and 3, `pnpm-lock.yaml` version 9, and Yarn classic `yarn.lock`. Unsupported formats get a clear error naming the format.
- Lockfiles are parsed and analysed but never stored. Only public registry metadata and OSV advisories are cached.
- Packages that don't resolve from registry.npmjs.org (private registries, git and file dependencies) are never looked up on the public registry, so private package names don't leak. They are reported as "not checked".
- The hosted API only ever connects to registry.npmjs.org and api.osv.dev. Package names are validated against npm's naming rules before they're used in a URL.
- Registry metadata is reduced to the fields Graft uses before it's cached. A full npm document can be over 7 MB (react); its cached summary is about 200 KB, and most packages come to a few kilobytes.
- The CLI works with no server: it talks to the registry and OSV directly and caches on disk.
- Publisher names are shown; email addresses from the registry are dropped and never stored.

## Non-goals

- Other ecosystems (PyPI, Cargo, Go modules). The analysis is built around npm's publishing model.
- Downloading or scanning package tarballs. Graft reads metadata, which is enough for every signal above and keeps the server from fetching arbitrary code.
- Proving a package is safe. Graft points at what deserves a human look.

## Definitions

| Term | Meaning |
|---|---|
| Introduced version | A package version present in the head lockfile and not in the base lockfile. |
| Publisher | The npm account that published a version (`_npmUser`), or the CI system for trusted publishing. |
| Provenance | A signed statement, published with the version, of which repository and workflow built it. |
| Trusted publishing | The version was published by CI through OIDC, without a long-lived npm token. |
| Path | The shortest chain of dependencies from a project's direct dependency down to a package. |

## Success criteria

- On a replay of a real account-takeover release, Graft flags the bad version with at least two independent signals and returns "block".
- A typical Dependabot bump (one direct dependency, a few transitive changes) is reviewed in under 5 seconds with a warm cache.
- A reviewer can tell, without opening the lockfile, which new packages came in and why.
