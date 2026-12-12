import { Search } from 'lucide-react'
import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from 'react'
import { KIND_WORDS, plural, versions } from '../lib/format'
import { changeId, type Change, type Report } from '../lib/types'
import { LEVEL_WORDS, LevelMark } from './LevelMark'
import { CELL_ICON, CELL_WORDS, CellMark } from './Sticker'

type Filter = 'flagged' | 'all'

interface Props {
  report: Report
  selected: string | null
  onSelect: (id: string) => void
  busy: boolean
}

const isFlagged = (c: Change) => c.level === 'review' || c.level === 'block'

function describe(c: Change): string {
  const fired = c.signals.filter((s) => s.level === 'review' || s.level === 'block').map((s) => s.title)
  return [
    `${c.name}, ${KIND_WORDS[c.kind].toLowerCase()} ${versions(c)}`,
    LEVEL_WORDS[c.level],
    ...fired,
  ].join('. ')
}

export function LabelList({ report, selected, onSelect, busy }: Props) {
  const flaggedCount = report.changes.filter(isFlagged).length
  const [filter, setFilter] = useState<Filter>(flaggedCount ? 'flagged' : 'all')
  const [query, setQuery] = useState('')
  const listRef = useRef<HTMLDivElement>(null)

  useEffect(() => setFilter(flaggedCount ? 'flagged' : 'all'), [report, flaggedCount])

  const shown = useMemo(() => {
    const q = query.trim().toLowerCase()
    return report.changes.filter(
      (c) => (filter === 'all' || isFlagged(c)) && (!q || c.name.toLowerCase().includes(q)),
    )
  }, [report, filter, query])

  const index = shown.findIndex((c) => changeId(c) === selected)

  function onKey(event: KeyboardEvent) {
    const last = shown.length - 1
    const next =
      event.key === 'ArrowDown' ? Math.min(last, index + 1)
      : event.key === 'ArrowUp' ? Math.max(0, index - 1)
      : event.key === 'Home' ? 0
      : event.key === 'End' ? last
      : null
    if (next === null || next < 0) return
    event.preventDefault()
    onSelect(changeId(shown[next]!))
  }

  useEffect(() => {
    if (!selected) return
    const row = listRef.current?.querySelector<HTMLElement>(`[data-id="${CSS.escape(selected)}"]`)
    row?.scrollIntoView({ block: 'nearest' })
  }, [selected])

  return (
    <section className="labels" aria-label="Changed packages" aria-busy={busy}>
      <div className="labels-tools">
        <div className="segmented" role="radiogroup" aria-label="Show">
          <button type="button" role="radio" aria-checked={filter === 'flagged'} onClick={() => setFilter('flagged')}>
            Needs a look <span className="count">{flaggedCount}</span>
          </button>
          <button type="button" role="radio" aria-checked={filter === 'all'} onClick={() => setFilter('all')}>
            All changes <span className="count">{report.changes.length}</span>
          </button>
        </div>
        <label className="search">
          <Search size={15} aria-hidden="true" />
          <span className="visually-hidden">Filter by package name</span>
          <input
            type="search"
            value={query}
            placeholder="Filter by name"
            onChange={(e) => setQuery(e.target.value)}
          />
        </label>
      </div>

      <div className="label-head" aria-hidden="true">
        <span className="col-name">Package</span>
        <span className="col-change">Change</span>
        <span className="col-cells">
          {report.cells.map((cell) => {
            const Icon = CELL_ICON[cell]
            return (
              <span key={cell} className="cell-head" title={CELL_WORDS[cell]}>
                <Icon size={14} strokeWidth={2} />
                <span className="cell-word">{CELL_WORDS[cell]}</span>
              </span>
            )
          })}
        </span>
      </div>

      {shown.length === 0 ? (
        <p className="labels-empty">
          {query
            ? `No changed package matches “${query}”.`
            : 'Nothing needs a look. Every change passed every check.'}{' '}
          {filter === 'flagged' && (
            <button type="button" className="link" onClick={() => setFilter('all')}>
              Show all {plural(report.changes.length, 'change')}
            </button>
          )}
        </p>
      ) : (
        <div
          ref={listRef}
          className="label-list"
          role="listbox"
          tabIndex={0}
          aria-label="Changed packages, worst first"
          aria-activedescendant={index >= 0 ? `label-${index}` : undefined}
          onKeyDown={onKey}
        >
          {shown.map((c, i) => {
            const id = changeId(c)
            return (
              <div
                key={id}
                id={`label-${i}`}
                data-id={id}
                role="option"
                aria-selected={id === selected}
                aria-label={describe(c)}
                className={`label-row level-row-${c.level}${id === selected ? ' is-selected' : ''}`}
                onClick={() => onSelect(id)}
              >
                <span className="col-mark"><LevelMark level={c.level} /></span>
                <span className="col-name">
                  <span className="pkg">{c.name}</span>
                  <span className="ver ver-inline">{versions(c)}</span>
                  <span className="via">
                    {c.path.length > 1 ? `via ${c.path.slice(0, -1).join(' › ')}` : c.kind === 'removed' ? 'no longer installed' : 'direct dependency'}
                    {c.dev && <span className="tag">dev</span>}
                  </span>
                </span>
                <span className="col-change">
                  <span className="ver">{versions(c)}</span>
                  <span className="kind">{KIND_WORDS[c.kind]}</span>
                </span>
                <span className="col-cells">
                  {report.cells.map((cell) => <CellMark key={cell} change={c} cell={cell} />)}
                </span>
              </div>
            )
          })}
        </div>
      )}
      {filter === 'flagged' && shown.length > 0 && !query && report.changes.length > flaggedCount && (
        <p className="labels-rest">
          {plural(report.changes.length - flaggedCount, 'other change')} passed every check.{' '}
          <button type="button" className="link" onClick={() => setFilter('all')}>Show all changes</button>
        </p>
      )}
    </section>
  )
}
