# 0004: Two outbound hosts, and private packages are never looked up

## Context

The API takes input from strangers and makes HTTP requests based on it. That's the setup for server-side request forgery. Separately, lockfiles often contain private packages (`@acme/billing` from a company registry, git dependencies). Looking those names up on the public registry would tell npm, and anyone watching, what a company's internal packages are called. It's also how dependency confusion attacks get their target list.

## Decision

- The HTTP client only ever builds URLs on `https://registry.npmjs.org/` and `https://api.osv.dev/v1/`. Redirects are disabled, so a response can't send it elsewhere.
- A package name must match npm's naming rules (relaxed to allow the capital letters old packages have) before it's put into a URL, and the scope separator is percent-encoded the way the registry expects.
- A package is looked up only when its lockfile entry resolves to the public registry (or Yarn's mirror of it). Git, file, workspace and other-registry packages are reported as "not checked" with the reason.

## Consequences

- The server can't be used to reach internal addresses or arbitrary hosts.
- A private package that happens to share a name with a public one isn't compared with the public one, which is correct: they're different packages.
- pnpm lockfiles don't record the registry for packages that have only an integrity hash, so those are assumed to come from the public registry. That matches pnpm's default and is documented in the parser.
