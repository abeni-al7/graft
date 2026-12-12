import { describe, expect, it } from 'vitest'
import hijack from '../src/examples/hijacked-release.json'
import zod from '../src/examples/zod-patch.json'
import { commentPrompt, flagged, markdown, unsupportedClaims } from '../src/lib/comment'
import { hijackLine, versions } from '../src/lib/format'
import { isLockfile, parsePullUrl } from '../src/lib/github'
import { chunkText } from '../src/lib/gemini'
import type { Report } from '../src/lib/types'

const blocked = hijack.report as unknown as Report
const routine = zod.report as unknown as Report

describe('pull request links', () => {
  it('reads owner, repo and number', () => {
    expect(parsePullUrl('https://github.com/vitejs/vite/pull/123/files')).toEqual({ owner: 'vitejs', repo: 'vite', number: 123 })
    expect(parsePullUrl(' https://github.com/a/b.git/pull/9 ')).toEqual({ owner: 'a', repo: 'b', number: 9 })
  })
  it('refuses anything that is not a GitHub pull request', () => {
    expect(parsePullUrl('https://gitlab.com/a/b/-/merge_requests/1')).toBeNull()
    expect(parsePullUrl('https://github.com/a/b/issues/1')).toBeNull()
    expect(parsePullUrl('javascript:alert(1)//github.com/a/b/pull/1')).toBeNull()
  })
  it('recognises lockfiles in subfolders', () => {
    expect(isLockfile('apps/web/pnpm-lock.yaml')).toBe(true)
    expect(isLockfile('package.json')).toBe(false)
  })
})

describe('review comment', () => {
  it('matches the CLI table and lists only flagged packages', () => {
    const text = markdown(blocked)
    expect(text).toContain('### Graft: block')
    expect(text).toContain('| ✖ | `fixture-logger` | 2.3.0 → 2.3.1 | direct dependency |')
    expect(text).not.toContain('fixture-date')
  })
  it('says a routine change is routine', () => {
    expect(markdown(routine)).toContain('### Graft: routine')
    expect(flagged(routine)).toHaveLength(0)
  })
  it('gives Gemini the findings and not the lockfile', () => {
    const prompt = commentPrompt(blocked)
    expect(prompt).toContain('fixture-env-loader')
    expect(prompt).not.toContain('sha512-')
  })
  it('lists claims in a draft that Graft never made', () => {
    const draft = 'Hold `fixture-logger` 2.3.1 and `left-pad`. See GHSA-xxxx-yyyy-zzzz and `2.3.1`.'
    expect(unsupportedClaims(blocked, draft)).toEqual(['left-pad', 'GHSA-xxxx-yyyy-zzzz'])
  })
})

describe('formatting', () => {
  it('joins combination reasons into one sentence', () => {
    expect(hijackLine(['Provenance dropped and a new install script'])).toBe(
      'Matches the pattern of a hijacked release: provenance dropped and a new install script.',
    )
  })
  it('shows versions by kind of change', () => {
    const logger = blocked.changes.find((c) => c.name === 'fixture-logger')!
    expect(versions(logger)).toBe('2.3.0 → 2.3.1')
  })
  it('drops Gemini thinking parts', () => {
    const chunk = JSON.stringify({ candidates: [{ content: { parts: [{ text: 'x', thought: true }, { text: 'Hold it.' }] } }] })
    expect(chunkText(chunk)).toBe('Hold it.')
  })
})
