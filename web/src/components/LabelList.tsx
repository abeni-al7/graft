import { Search } from 'lucide-react'
import { Fragment, useEffect, useMemo, useRef, useState, type CSSProperties, type KeyboardEvent } from 'react'
import { KIND_WORDS, plural, versions } from '../lib/format'
import { changeId, type Change, type Report } from '../lib/types'
import { LEVEL_WORDS, LevelMark } from './LevelMark'
import { CELL_ICON, CELL_SHORT, CELL_WORDS, CellMark } from './Sticker'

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
  const [filter, setFilter] = useState<Filter>('all')
  const [query, setQuery] = useState('')
  const listRef = useRef<HTMLDivElement>(null)

  useEffect(() => setFilter('all'), [report])
  // Stickers stamp into their cells once per report, not on every selection.
  const [fresh, setFresh] = useState(true)
  useEffect(() => {
    setFresh(true)
    const t = window.setTimeout(() => setFresh(false), 1300)
    return () => window.clearTimeout(t)
  }, [report])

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
      event.key === 'ArrowDown'
        ? Math.min(last, index + 1)
        : event.key === 'ArrowUp'
          ? Math.max(0, index - 1)
          : event.key === 'Home'
            ? 0
            : event.key === 'End'
              ? last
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
          <button
            type="button"
            role="radio"
            aria-checked={filter === 'flagged'}
            onClick={() => setFilter('flagged')}
          >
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
                <span className="cell-short">{CELL_SHORT[cell]}</span>
              </span>
            )
          })}
        </span>
      </div>
      <p className="cell-legend" aria-hidden="true">
        Stickers, left to right: advisory, install script, publisher, provenance, age, origin.
      </p>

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
        <div className="label-scroll">
          <div
            ref={listRef}
            key={report.generated_at}
            className={`label-list${fresh ? ' is-fresh' : ''}`}
            role="listbox"
            tabIndex={0}
            aria-label="Changed packages, worst first"
            aria-activedescendant={index >= 0 ? `label-${index}` : undefined}
            onKeyDown={onKey}
          >
            {shown.map((c, i) => {
              const id = changeId(c)
              const firstQuiet = i > 0 && !isFlagged(c) && isFlagged(shown[i - 1]!)
              return (
                <Fragment key={id}>
                  {firstQuiet && (
                    <div className="label-divider" role="presentation">
                      {plural(shown.length - i, 'other change')}: nothing needs a look
                    </div>
                  )}
                  <div
                    id={`label-${i}`}
                    data-id={id}
                    role="option"
                    aria-selected={id === selected}
                    aria-label={describe(c)}
                    className={`label-row level-row-${c.level}${id === selected ? ' is-selected' : ''}`}
                    style={{ '--row': Math.min(i, 14) } as CSSProperties}
                    onClick={() => onSelect(id)}
                  >
                    <span className="col-mark">
                      <LevelMark level={c.level} />
                    </span>
                    <span className="col-name">
                      <span className="pkg">{c.name}</span>
                      <span className="ver ver-inline">{versions(c)}</span>
                      <span className="via">
                        {c.path.length > 1
                          ? `via ${c.path.slice(0, -1).join(' › ')}`
                          : c.kind === 'removed'
                            ? 'no longer installed'
                            : 'direct dependency'}
                        {c.dev && <span className="tag">dev</span>}
                      </span>
                    </span>
                    <span className="col-change">
                      <span className="ver">{versions(c)}</span>
                      <span className="kind">{KIND_WORDS[c.kind]}</span>
                    </span>
                    <span className="col-cells">
                      {report.cells.map((cell) => (
                        <CellMark key={cell} change={c} cell={cell} />
                      ))}
                    </span>
                  </div>
                </Fragment>
              )
            })}
          </div>
          {filter === 'flagged' && !query && report.changes.length > flaggedCount && (
            <p className="labels-rest">
              {plural(report.changes.length - flaggedCount, 'other change')} passed every check.{' '}
              <button type="button" className="link" onClick={() => setFilter('all')}>
                Show them
              </button>
            </p>
          )}
        </div>
      )}
    </section>
  )
}
