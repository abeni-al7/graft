// The pull request comment: a Markdown table built from the report (the same
// shape as `graft diff --format markdown`), and the prompt that asks Gemini
// to turn the same findings into prose.

import { hijackLine, versions } from './format'
import type { Change, Report } from './types'

const VERDICT = { block: 'block', review: 'needs a look', routine: 'routine' } as const
const MARK = { block: '✖', review: '▲', note: '·', good: '✓' } as const

export const flagged = (r: Report) => r.changes.filter((c) => c.level === 'review' || c.level === 'block')

function counts(r: Report): string {
  if (r.mode === 'audit') return `${r.counts.added} packages checked.`
  const parts = (['added', 'upgraded', 'downgraded', 'removed'] as const)
    .filter((k) => r.counts[k])
    .map((k) => `${r.counts[k]} ${k}`)
  return (parts.join(', ') || 'no package changes') + '.'
}

function checks(c: Change): string[] {
  const list = c.signals.filter((s) => s.level === 'review' || s.level === 'block').map((s) => s.title)
  if (c.reasons.length) list.unshift(`**${hijackLine(c.reasons)}**`)
  return list
}

function change(c: Change): string {
  return c.kind === 'added' ? `${c.after} (new)` : c.kind === 'removed' ? `${c.before} removed` : versions(c)
}

export function markdown(r: Report): string {
  const out = [`### Graft: ${VERDICT[r.verdict]}`, '', `${r.headline} ${counts(r)}`, '']
  const rows = flagged(r)
  if (rows.length) {
    out.push("| | Package | Change | Why it's here | What to check |", '|---|---|---|---|---|')
    for (const c of rows) {
      const via =
        c.path
          .slice(0, -1)
          .map((p) => `\`${p}\``)
          .join(' > ') || 'direct dependency'
      const what = checks(c)
        .map((x) => x.replaceAll('|', '\\|'))
        .join('<br>')
      out.push(`| ${MARK[c.level]} | \`${c.name}\` | ${change(c)} | ${via} | ${what} |`)
    }
    out.push('')
  }
  for (const e of r.errors) out.push(`> ${e}`, '')
  out.push('<sub>Checked against the npm registry and OSV by Graft.</sub>')
  return out.join('\n') + '\n'
}

export function commentPrompt(r: Report): string {
  const findings = flagged(r).map((c) => ({
    package: c.name,
    change: change(c),
    why_installed: c.path.join(' > '),
    hijack_pattern: c.reasons,
    signals: c.signals.filter((s) => s.level !== 'good').map((s) => `${s.level}: ${s.title}. ${s.detail}`),
  }))
  return `You are helping an engineer review a pull request that changes a JavaScript lockfile.
A tool called Graft has already checked every new package version against the npm registry and
the OSV advisory database. Write the review comment the engineer will post on the pull request.

Rules:
- Use only the findings below. Do not add packages, versions, advisories or risks that are not
  listed, and do not speculate about what a script does.
- Start with one sentence giving the overall verdict: "${VERDICT[r.verdict]}".
- Then one short paragraph per flagged package, most serious first, saying what was found and
  the concrete thing to check before merging (for example: read the install script, compare the
  release with the repository's tags, ask the maintainer why provenance is missing).
- Write package names in backticks. Plain Markdown, no headings, under 220 words.
- If nothing is flagged, say the change looks routine in one or two sentences.

Overall: ${r.headline} ${counts(r)}
Findings (JSON):
${JSON.stringify(findings, null, 2)}
`
}

// The draft may only restate what Graft found. Anything in backticks that
// isn't a flagged package, and any advisory id Graft didn't report, is listed
// so the reviewer can delete it before posting.
export function unsupportedClaims(r: Report, draft: string): string[] {
  const names = new Set(flagged(r).flatMap((c) => [c.name, ...c.path]))
  const ids = new Set(
    r.changes.flatMap((c) => [...c.advisories, ...c.fixed_advisories].flatMap((a) => [a.id, ...a.aliases])),
  )
  const versionsSeen = new Set(r.changes.flatMap((c) => [c.before, c.after].filter(Boolean) as string[]))
  const extra = new Set<string>()
  for (const match of draft.matchAll(/`([^`\n]+)`/g)) {
    const token = match[1]!.trim()
    const name = token.replace(/@[^@/]*$/, '')
    if (!names.has(token) && !names.has(name) && !versionsSeen.has(token)) extra.add(token)
  }
  for (const match of draft.matchAll(/\b(GHSA-[\w-]+|CVE-\d{4}-\d+|MAL-\d{4}-\d+)\b/g)) {
    if (!ids.has(match[1]!)) extra.add(match[1]!)
  }
  return [...extra]
}
