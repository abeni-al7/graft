# 0006: Pull request lockfiles are fetched by the browser

## Context

The fastest way to use Graft is to paste a pull request link. Something has to fetch the lockfile from the base and head commits. GitHub allows 60 unauthenticated API requests an hour per IP address; a server doing this for every visitor would hit that limit almost at once, or need a token.

## Decision

The browser calls GitHub directly. It reads the pull request (base and head commits, and the head repository, which differs for forks), lists the changed files to find the lockfile, and downloads both versions from raw.githubusercontent.com. Both hosts allow cross-origin requests. Then it sends the two texts to the Graft API like any other review.

## Consequences

- Each visitor has their own 60-an-hour budget, and a review uses two API requests. When it runs out, the error says so and points to dropping the files instead.
- The server holds no GitHub token and can't be used to read private repositories.
- Only public repositories work from a link. Private ones work by dropping the files, or with the CLI in CI.
- A lockfile added by the pull request (no base version) becomes an audit of the new file.
