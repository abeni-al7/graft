// The report the Python core produces (graft.review.build_report), as JSON.

export type Level = 'good' | 'note' | 'review' | 'block'
export type Verdict = 'routine' | 'review' | 'block'
export type Cell = 'advisory' | 'script' | 'publisher' | 'provenance' | 'age' | 'origin'
export type CellState = 'fired' | 'clear' | 'unchecked'
export type Kind = 'added' | 'upgraded' | 'downgraded' | 'removed'

export interface Signal {
  cell: Cell | 'other'
  level: Level
  title: string
  detail: string
}

export interface VersionFacts {
  time: string | null
  publisher: string | null
  trusted: boolean
  provenance: boolean
  scripts: Record<string, string>
  deprecated: string | null
}

export interface Advisory {
  id: string
  aliases: string[]
  summary: string
  severity: 'MALICIOUS' | 'CRITICAL' | 'HIGH' | 'MODERATE' | 'LOW' | 'UNRATED'
  published: string | null
  fixed: string[]
  url: string
}

export interface Change {
  kind: Kind
  name: string
  before: string | null
  after: string | null
  compared_with: string | null
  dev: boolean
  source: string
  path: string[]
  level: Level
  reasons: string[]
  blocking?: Cell[]
  signals: Signal[]
  cells: Record<Cell, CellState>
  facts: {
    after?: VersionFacts | null
    before?: VersionFacts | null
    maintainers?: string[]
    created?: string | null
    latest?: string | null
  }
  advisories: Advisory[]
  fixed_advisories: Advisory[]
}

export interface LockfileInfo {
  format: string
  packages: number
  direct: number
}

export interface Report {
  version: number
  generated_at: string
  mode: 'diff' | 'audit'
  base: LockfileInfo | null
  head: LockfileInfo
  verdict: Verdict
  headline: string
  counts: Record<Kind, number>
  levels: Record<Level, number>
  cells: Cell[]
  changes: Change[]
  notes: string[]
  errors: string[]
}

export interface LockfileInput {
  name: string
  text: string
}

export interface Example {
  id: string
  title: string
  about: string
  fixture: boolean
  base: LockfileInput
  head: LockfileInput
  report: Report
}

export const changeId = (c: Change) => `${c.kind}:${c.name}:${c.before ?? ''}:${c.after ?? ''}`
