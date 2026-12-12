# 0008: Gemini only restates findings, and the draft is checked

## Context

Reviewers want a written comment, not only a table. A language model writes good prose but will happily add a plausible advisory number or a package that wasn't in the change. In a security review that's worse than no comment.

## Decision

- The key belongs to the user. It's kept in the browser (session storage, or local storage if they tick "remember") and sent straight to Google. Graft's server never sees it.
- Gemini receives the computed findings as JSON: package, change, path, signals. Never the lockfile.
- The prompt tells it to use only those findings. After the draft arrives, the website checks it: every package name in backticks must be a flagged package or on its path, and every GHSA, CVE or MAL id must be one Graft reported. Anything else is listed under the draft with a request to remove it before posting.
- The Markdown table, which needs no model, is always available and is the same table the CLI prints.

## Consequences

- The model can still phrase things badly, but it can't slip in a claim that isn't visibly flagged.
- The check is deliberately simple text matching. It catches invented names and ids, which are the claims that matter here.
