# 0002: Compare each new version with the one it replaces; combinations block

## Context

The npm takeovers that did damage (event-stream in 2018, ua-parser-js in 2021, the nx and Shai-Hulud releases in 2025) were visible in public metadata before any advisory existed. What stood out was a change from the previous release: a new publisher, no provenance where there used to be some, an install script that wasn't there before, a version only hours old.

Taken one at a time, each of those is common and usually harmless. Maintainers hand over releases, projects add native builds, Dependabot opens a pull request minutes after a release. A tool that blocks on any of them gets ignored within a week.

## Decision

Every new version is compared with the version it replaces (or, for a new copy of an installed package, the newest version already installed). Each check produces a signal with a level:

| Level | Meaning | Examples |
|---|---|---|
| block | stop and check before merging | OSV says malicious; critical advisory; the version has been removed from the registry |
| review | needs a look | new install script; first release by this publisher; provenance dropped; version under 72 hours old; package under 30 days old; moderate or high advisory the old version didn't have; not from the public registry; no integrity hash |
| note | worth knowing | install script unchanged; a different publisher who has published this package before; an advisory the old version already had |
| good | positive | fixes an advisory; now published with provenance |

A change is blocked when two review signals from these pairs fire together, because each pair is the shape of a real takeover:

- different publisher and no provenance
- different publisher and a new install script
- provenance dropped and a new install script
- a version under 72 hours old with a new install script

"First release by this publisher" checks every earlier version's publisher, not only the previous one. Projects with several maintainers (express has four) rotate who publishes, and only a never-seen account is a signal.

## Consequences

- A big routine upgrade stays quiet. The express 4.17 to 4.21 example has 73 changed packages and four that need a look, each for a reason a reviewer can check.
- The thresholds (72 hours, 30 days) are constants in `signals.py`, not settings. Making them configurable is easy later; picking good defaults matters more.
- Graft can't see an attacker who keeps the same publisher, provenance and scripts. Nothing that reads only metadata can.
