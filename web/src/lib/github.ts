// Fetches a public pull request's lockfiles straight from GitHub in the
// browser. GitHub's unauthenticated API allows 60 requests an hour per visitor;
// a review uses two or three.

import type { LockfileInput } from './types'

const LOCKFILES = ['package-lock.json', 'npm-shrinkwrap.json', 'pnpm-lock.yaml', 'yarn.lock']
const PR_URL = /^https?:\/\/github\.com\/([\w.-]+)\/([\w.-]+)\/pull\/(\d+)/

export class GitHubError extends Error {}

export interface PullRequest {
  repo: string
  number: number
  title: string
  base: LockfileInput | null
  head: LockfileInput
  path: string
  others: string[]
}

export function parsePullUrl(text: string): { owner: string; repo: string; number: number } | null {
  const match = PR_URL.exec(text.trim())
  if (!match) return null
  return { owner: match[1]!, repo: match[2]!.replace(/\.git$/, ''), number: Number(match[3]) }
}

export function isLockfile(path: string): boolean {
  return LOCKFILES.includes(path.split('/').pop() ?? '')
}

async function github<T>(path: string): Promise<T> {
  const response = await fetch(`https://api.github.com${path}`, {
    headers: { accept: 'application/vnd.github+json' },
  })
  if (response.status === 404) {
    throw new GitHubError("GitHub can't find that pull request. Graft reads public repositories only.")
  }
  if (response.status === 403 || response.status === 429) {
    throw new GitHubError(
      "GitHub's hourly limit for this browser is used up. Drop the two lockfiles instead, or try again later.",
    )
  }
  if (!response.ok) throw new GitHubError(`GitHub answered ${response.status}.`)
  return response.json() as Promise<T>
}

async function raw(repo: string, sha: string, path: string): Promise<string | null> {
  const url = `https://raw.githubusercontent.com/${repo}/${sha}/${path.split('/').map(encodeURIComponent).join('/')}`
  const response = await fetch(url)
  if (response.status === 404) return null
  if (!response.ok) throw new GitHubError(`Couldn't download ${path} from GitHub.`)
  return response.text()
}

interface PullJson {
  title: string
  base: { sha: string; repo: { full_name: string } }
  head: { sha: string; repo: { full_name: string } | null }
}
interface FileJson {
  filename: string
  status: string
}

export async function fetchPullRequest(url: string, preferred?: string): Promise<PullRequest> {
  const parsed = parsePullUrl(url)
  if (!parsed) throw new GitHubError('That isn’t a GitHub pull request link.')
  const { owner, repo, number } = parsed
  const pull = await github<PullJson>(`/repos/${owner}/${repo}/pulls/${number}`)
  const files = await github<FileJson[]>(`/repos/${owner}/${repo}/pulls/${number}/files?per_page=100`)
  const lockfiles = files.filter((f) => isLockfile(f.filename) && f.status !== 'removed')
  if (lockfiles.length === 0) {
    throw new GitHubError(
      'This pull request doesn’t change a package-lock.json, pnpm-lock.yaml or yarn.lock.',
    )
  }
  const chosen = lockfiles.find((f) => f.filename === preferred) ?? lockfiles[0]!
  if (!pull.head.repo) throw new GitHubError('The branch for this pull request was deleted.')
  const name = chosen.filename.split('/').pop()!
  const [baseText, headText] = await Promise.all([
    chosen.status === 'added' ? null : raw(pull.base.repo.full_name, pull.base.sha, chosen.filename),
    raw(pull.head.repo.full_name, pull.head.sha, chosen.filename),
  ])
  if (headText === null) throw new GitHubError(`Couldn't download ${chosen.filename} from GitHub.`)
  return {
    repo: `${owner}/${repo}`,
    number,
    title: pull.title,
    base: baseText === null ? null : { name, text: baseText },
    head: { name, text: headText },
    path: chosen.filename,
    others: lockfiles.map((f) => f.filename).filter((f) => f !== chosen.filename),
  }
}
