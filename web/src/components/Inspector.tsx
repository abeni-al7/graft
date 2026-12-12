import { ChevronRight, ExternalLink } from 'lucide-react'
import { date, dateTime, hijackLine, KIND_WORDS, scripts } from '../lib/format'
import type { Advisory, Change, VersionFacts } from '../lib/types'
import { Copy } from './Copy'
import { LEVEL_WORDS, LevelMark } from './LevelMark'
import { Sticker } from './Sticker'

interface Row {
  label: string
  before: string
  after: string
  pre?: boolean
}

function trust(v: VersionFacts | null | undefined): string {
  if (!v) return 'unknown'
  if (v.trusted && v.provenance) return 'Trusted publishing, with provenance'
  if (v.trusted) return 'Trusted publishing'
  if (v.provenance) return 'Provenance'
  return 'None'
}

function rows(c: Change): Row[] {
  const before = c.facts.before
  const after = c.facts.after
  return [
    { label: 'Publisher', before: before?.publisher ?? 'unknown', after: after?.publisher ?? 'unknown' },
    { label: 'Published', before: dateTime(before?.time), after: dateTime(after?.time) },
    { label: 'Build record', before: trust(before), after: trust(after) },
    { label: 'Install scripts', before: scripts(before?.scripts), after: scripts(after?.scripts), pre: true },
    { label: 'Deprecated', before: before?.deprecated ?? 'no', after: after?.deprecated ?? 'no' },
  ]
}

function npmUrl(name: string, version: string) {
  return `https://www.npmjs.com/package/${name}/v/${version}`
}

export function Inspector({ change }: { change: Change | null }) {
  if (!change) {
    return (
      <div className="inspector-empty">
        <p>Select a package to see the evidence behind its label.</p>
      </div>
    )
  }
  const c = change
  const order = ['block', 'review', 'note']
  const raised = c.signals
    .filter((s) => s.level !== 'good')
    .sort((a, b) => order.indexOf(a.level) - order.indexOf(b.level))
  const good = c.signals.filter((s) => s.level === 'good')
  const comparing = c.compared_with && c.after && c.facts.after
  const diffCommand =
    c.before && c.after ? `npm diff --diff=${c.name}@${c.before} --diff=${c.name}@${c.after}` : null

  return (
    <article className="inspector-body" aria-labelledby="inspected-name">
      <header className="dispense">
        <div className={`label-band${c.level === 'block' ? ' is-hold' : ''}`}>
          <span className="band-level">
            {c.level !== 'good' && <LevelMark level={c.level} size={14} />}
            {LEVEL_WORDS[c.level]}
          </span>
          <span>
            {KIND_WORDS[c.kind]}
            {c.dev ? ', dev dependency' : ''}
          </span>
        </div>
        <h2 id="inspected-name">{c.name}</h2>
        <dl className="label-fields">
          <div>
            <dt>Strength</dt>
            <dd className="ver">{c.after ?? 'none'}</dd>
          </div>
          <div>
            <dt>Replaces</dt>
            <dd className="ver">{c.before ? <s>{c.before}</s> : c.kind === 'removed' ? '' : 'nothing'}</dd>
          </div>
          <div>
            <dt>Supplied by</dt>
            <dd>{c.facts.after?.publisher ?? (c.source !== 'registry' ? c.source : 'unknown')}</dd>
          </div>
          <div>
            <dt>Dated</dt>
            <dd>{date(c.facts.after?.time)}</dd>
          </div>
        </dl>
        <nav className="why" aria-label="Why it's installed">
          <span className="why-label">Installed because</span>
          {c.path.length <= 1 ? (
            <span>
              {c.kind === 'removed' ? 'it was a dependency before this change' : 'you depend on it directly'}
            </span>
          ) : (
            <ol>
              {c.path.map((step, i) => (
                <li key={`${step}-${i}`}>
                  {i > 0 && <ChevronRight size={13} aria-hidden="true" />}
                  <span className={i === c.path.length - 1 ? 'why-self' : undefined}>
                    {i === 0 ? `you depend on ${step}` : step}
                  </span>
                </li>
              ))}
            </ol>
          )}
        </nav>
      </header>

      {c.reasons.length > 0 && <p className="hold">{hijackLine(c.reasons)}</p>}

      {raised.length > 0 && (
        <section className="block-section" aria-label="Warnings">
          <ul className="signals">
            {raised.map((s, i) => (
              <li key={i}>
                <Sticker signal={s} />
                {s.detail && <p>{s.detail}</p>}
              </li>
            ))}
          </ul>
        </section>
      )}
      {raised.length === 0 && c.kind !== 'removed' && (
        <p className="clean">Every check passed for this version.</p>
      )}

      {comparing && (
        <section className="block-section">
          <h3>Compared with {c.compared_with}</h3>
          <table className="registration">
            <thead>
              <tr>
                <th scope="col">
                  <span className="visually-hidden">Fact</span>
                </th>
                <th scope="col">{c.compared_with}</th>
                <th scope="col">{c.after}</th>
              </tr>
            </thead>
            <tbody>
              {rows(c).map((r) => {
                const changed = r.before !== r.after && r.label !== 'Published'
                return (
                  <tr key={r.label} className={changed ? 'is-changed' : undefined}>
                    <th scope="row">{r.label}</th>
                    <td className={changed ? 'was' : undefined}>
                      {r.pre ? <code>{r.before}</code> : r.before}
                    </td>
                    <td className={changed ? 'now' : undefined}>
                      {r.pre ? <code>{r.after}</code> : r.after}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </section>
      )}
      {!comparing && c.facts.after && (
        <section className="block-section">
          <h3>This version</h3>
          <dl className="facts">
            <dt>Publisher</dt>
            <dd>{c.facts.after.publisher ?? 'unknown'}</dd>
            <dt>Published</dt>
            <dd>{dateTime(c.facts.after.time)}</dd>
            <dt>Build record</dt>
            <dd>{trust(c.facts.after)}</dd>
            <dt>Install scripts</dt>
            <dd>
              <code>{scripts(c.facts.after.scripts)}</code>
            </dd>
            <dt>Package created</dt>
            <dd>{date(c.facts.created)}</dd>
          </dl>
        </section>
      )}

      {(c.advisories.length > 0 || c.fixed_advisories.length > 0) && (
        <section className="block-section">
          <h3>Advisories</h3>
          <ul className="advisories">
            {c.advisories.map((a) => (
              <AdvisoryItem key={a.id} advisory={a} />
            ))}
            {c.fixed_advisories.map((a) => (
              <AdvisoryItem key={a.id} advisory={a} fixed />
            ))}
          </ul>
        </section>
      )}

      {good.length > 0 && (
        <ul className="good-list">
          {good.map((s, i) => (
            <li key={i}>
              {s.title}
              {s.detail ? `: ${s.detail}` : ''}
            </li>
          ))}
        </ul>
      )}

      <footer className="inspector-links">
        {c.after && (
          <a href={npmUrl(c.name, c.after)} target="_blank" rel="noreferrer">
            {c.name}@{c.after} on npm <ExternalLink size={13} aria-hidden="true" />
          </a>
        )}
        {c.facts.maintainers && c.facts.maintainers.length > 0 && (
          <p>Maintainers: {c.facts.maintainers.join(', ')}</p>
        )}
        {diffCommand && (
          <div className="diff-command">
            <code>{diffCommand}</code>
            <Copy text={diffCommand} label="Copy" />
          </div>
        )}
      </footer>
    </article>
  )
}

function AdvisoryItem({ advisory: a, fixed }: { advisory: Advisory; fixed?: boolean }) {
  return (
    <li className={fixed ? 'is-fixed' : undefined}>
      <a href={a.url} target="_blank" rel="noreferrer">
        {a.id}
      </a>{' '}
      <span className="severity">{fixed ? 'Fixed by this change' : a.severity.toLowerCase()}</span>
      <p>{a.summary}</p>
      {!fixed && (
        <p className="fixed-in">
          {a.fixed.length ? `Fixed in ${a.fixed.join(', ')}` : 'No fixed version yet'}
        </p>
      )}
    </li>
  )
}
