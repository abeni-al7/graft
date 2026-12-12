import { Play, TriangleExclamationPoint } from 'lucide-react'
import type { Progress } from '../lib/api'
import { date, plural, time } from '../lib/format'
import type { Report } from '../lib/types'
import { LevelMark } from './LevelMark'

export type Source =
  | { kind: 'example'; title: string; about: string; fixture: boolean; live?: boolean }
  | { kind: 'pr'; repo: string; number: number; title: string; url: string; path: string }
  | { kind: 'files'; head: string; base: string | null }

const WORDS = { block: 'Block', review: 'Needs a look', routine: 'Routine' } as const
const LEVEL = { block: 'block', review: 'review', routine: 'good' } as const

interface Props {
  report: Report | null
  source: Source | null
  status: { phase: 'github' } | { phase: 'review'; progress: Progress | null } | null
  error: string | null
  onRunLive: () => void
}

function counts(r: Report): string {
  if (r.mode === 'audit') return `${plural(r.head.packages, 'package')} checked.`
  const parts = (['added', 'upgraded', 'downgraded', 'removed'] as const)
    .filter((k) => r.counts[k])
    .map((k) => `${r.counts[k]} ${k}`)
  return parts.length ? `${parts.join(', ')}.` : 'No packages changed.'
}

function statusText(status: NonNullable<Props['status']>): string {
  if (status.phase === 'github') return 'Fetching the lockfiles from GitHub…'
  const p = status.progress
  if (!p) return 'Starting the review…'
  if (p.phase === 'registry') return `Reading the registry: ${p.done} of ${plural(p.total, 'package')}`
  return 'Checking OSV for advisories…'
}

export function VerdictStrip({ report, source, status, error, onRunLive }: Props) {
  const progress =
    status?.phase === 'review' && status.progress?.phase === 'registry' && status.progress.total
      ? status.progress.done / status.progress.total
      : null

  return (
    <section className={`verdict${report ? ` verdict-${report.verdict}` : ''}`} aria-live="polite">
      <div className="verdict-main">
        {report && (
          <>
            <p className="verdict-word">
              <LevelMark level={LEVEL[report.verdict]} size={22} />
              {WORDS[report.verdict]}
            </p>
            <p className="verdict-headline">
              {report.headline} <span className="verdict-counts">{counts(report)}</span>
            </p>
          </>
        )}
      </div>
      <div className="verdict-side">
        {status ? (
          <div className="status">
            <p>{statusText(status)}</p>
            <div
              className="meter"
              role="progressbar"
              aria-label="Review progress"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={progress === null ? undefined : Math.round(progress * 100)}
            >
              <span
                style={{ transform: `scaleX(${progress ?? 0.08})` }}
                className={progress === null ? 'is-waiting' : ''}
              />
            </div>
          </div>
        ) : error ? (
          <p className="error">
            <TriangleExclamationPoint size={16} aria-hidden="true" /> {error}
          </p>
        ) : source ? (
          <SourceLine source={source} report={report} onRunLive={onRunLive} />
        ) : null}
      </div>
    </section>
  )
}

function SourceLine({
  source,
  report,
  onRunLive,
}: {
  source: Source
  report: Report | null
  onRunLive: () => void
}) {
  if (source.kind === 'example') {
    return (
      <div className="source">
        <p>
          <strong>Example: {source.title}.</strong>{' '}
          {source.fixture ? (
            'A fixture with made-up packages; registry data invented to match the 2025 account takeovers.'
          ) : source.live ? (
            `Reviewed live against the registry and OSV at ${time(report?.generated_at)}.`
          ) : (
            <>
              Real registry data, saved with the site on{' '}
              <span className="nowrap">{date(report?.generated_at)}</span>.
            </>
          )}
        </p>
        {!source.fixture && !source.live && (
          <button type="button" className="button-quiet" onClick={onRunLive}>
            <Play size={14} aria-hidden="true" /> Run again live
          </button>
        )}
      </div>
    )
  }
  if (source.kind === 'pr') {
    return (
      <div className="source">
        <p>
          <a href={source.url} target="_blank" rel="noreferrer">
            {source.repo} #{source.number}
          </a>{' '}
          {source.title}. <span className="source-path">{source.path}</span>
        </p>
      </div>
    )
  }
  return (
    <div className="source">
      <p>
        {source.base
          ? `${source.base || 'pasted'} compared with ${source.head || 'pasted'}`
          : `Every package in ${source.head || 'the pasted lockfile'}`}
      </p>
    </div>
  )
}
