import { FileDiff, GitPullRequest } from 'lucide-react'
import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import { CommentPanel } from './components/CommentPanel'
import { ComparePanel } from './components/ComparePanel'
import { Inspector } from './components/Inspector'
import { LabelList } from './components/LabelList'
import { Logo } from './components/Logo'
import { VerdictStrip, type Source } from './components/VerdictStrip'
import { requestReview, ReviewError, type Progress } from './lib/api'
import { fetchPullRequest, GitHubError, parsePullUrl } from './lib/github'
import { changeId, type Example, type LockfileInput, type Report } from './lib/types'

const EXAMPLES = import.meta.glob<Example>('./examples/*.json', { import: 'default' })
const EXAMPLE_IDS = ['express-upgrade', 'vite-major', 'zod-patch', 'hijacked-release'] as const
const EXAMPLE_TITLES: Record<(typeof EXAMPLE_IDS)[number], string> = {
  'express-upgrade': 'Express 4.17 to 4.21',
  'vite-major': 'Vite 6.0 to 7.1',
  'zod-patch': 'Zod 3.23 to 3.24',
  'hijacked-release': 'A hijacked release (fixture)',
}
const DEFAULT_EXAMPLE = 'express-upgrade'

type Status = { phase: 'github' } | { phase: 'review'; progress: Progress | null } | null
type Tab = 'evidence' | 'comment'

function loadExample(id: string): Promise<Example> | null {
  const load = EXAMPLES[`./examples/${id}.json`]
  return load ? load() : null
}

export function App() {
  const [report, setReport] = useState<Report | null>(null)
  const [source, setSource] = useState<Source | null>(null)
  const [inputs, setInputs] = useState<{ head: LockfileInput; base: LockfileInput | null } | null>(null)
  const [exampleId, setExampleId] = useState<string>('')
  const [selected, setSelected] = useState<string | null>(null)
  // Each package's evidence starts at its label, not where the last one was scrolled to.
  const panelRef = useRef<HTMLDivElement>(null)
  const [status, setStatus] = useState<Status>(null)
  const [error, setError] = useState<string | null>(null)
  const [comparing, setComparing] = useState(false)
  const [prUrl, setPrUrl] = useState('')
  const [tab, setTab] = useState<Tab>('evidence')
  useEffect(() => {
    panelRef.current?.scrollTo({ top: 0 })
  }, [selected, tab, report])
  const abort = useRef<AbortController | null>(null)
  const inspectorRef = useRef<HTMLElement>(null)

  const show = useCallback((next: Report) => {
    setReport(next)
    setSelected(next.changes[0] ? changeId(next.changes[0]) : null)
    setTab('evidence')
  }, [])

  const openExample = useCallback(
    async (id: string) => {
      const example = await loadExample(id)
      if (!example) return
      abort.current?.abort()
      setStatus(null)
      setError(null)
      setExampleId(id)
      setInputs({ head: example.head, base: example.base })
      setSource({ kind: 'example', title: example.title, about: example.about, fixture: example.fixture })
      show(example.report)
      history.replaceState(null, '', `#example=${id}`)
    },
    [show],
  )

  const run = useCallback(
    async (head: LockfileInput, base: LockfileInput | null, nextSource: Source) => {
      abort.current?.abort()
      const controller = new AbortController()
      abort.current = controller
      setError(null)
      setStatus({ phase: 'review', progress: null })
      try {
        const result = await requestReview(
          head,
          base,
          (progress) => setStatus({ phase: 'review', progress }),
          controller.signal,
        )
        setInputs({ head, base })
        setSource(nextSource)
        setExampleId(nextSource.kind === 'example' ? exampleId : '')
        show(result)
      } catch (e) {
        if ((e as Error).name === 'AbortError') return
        setError(e instanceof ReviewError ? e.message : 'The review failed. Try again.')
      } finally {
        if (abort.current === controller) setStatus(null)
      }
    },
    [show, exampleId],
  )

  const reviewPull = useCallback(
    async (url: string) => {
      if (!parsePullUrl(url)) {
        setError('Paste a link like https://github.com/owner/repo/pull/123.')
        return
      }
      setError(null)
      setStatus({ phase: 'github' })
      try {
        const pr = await fetchPullRequest(url)
        history.replaceState(null, '', `?pr=${encodeURIComponent(url.trim())}`)
        await run(pr.head, pr.base, {
          kind: 'pr',
          repo: pr.repo,
          number: pr.number,
          title: pr.title,
          url: url.trim(),
          path: pr.path,
        })
      } catch (e) {
        setStatus(null)
        setError(e instanceof GitHubError ? e.message : "Couldn't read the pull request from GitHub.")
      }
    },
    [run],
  )

  // First load: a pull request from the address, an example named in the hash, or the default example.
  useEffect(() => {
    const pr = new URLSearchParams(location.search).get('pr')
    const hash = /example=([\w-]+)/.exec(location.hash)?.[1]
    openExample(hash && EXAMPLE_IDS.includes(hash as never) ? hash : DEFAULT_EXAMPLE)
    if (pr) {
      setPrUrl(pr)
      reviewPull(pr)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const current = useMemo(
    () => report?.changes.find((c) => changeId(c) === selected) ?? null,
    [report, selected],
  )

  function select(id: string) {
    setSelected(id)
    setTab('evidence')
    if (window.matchMedia('(max-width: 900px)').matches) {
      inspectorRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }

  function submitPull(event: FormEvent) {
    event.preventDefault()
    reviewPull(prUrl)
  }

  const busy = status !== null

  return (
    <div className="app">
      <header className="rail">
        <a className="brand" href="/" aria-label="Graft home">
          <Logo />
          <span>Graft</span>
        </a>
        <form className="pr-form" onSubmit={submitPull} noValidate aria-label="Review a pull request">
          <label className="pr-field">
            <GitPullRequest size={16} aria-hidden="true" />
            <span className="visually-hidden">GitHub pull request link</span>
            <input
              type="url"
              inputMode="url"
              placeholder="Paste a GitHub pull request link"
              value={prUrl}
              onChange={(e) => setPrUrl(e.target.value)}
            />
          </label>
          <button type="submit" className="button button-rail" disabled={busy}>
            Review
          </button>
        </form>
        <div className="rail-actions">
          <button
            type="button"
            className="button-rail-quiet"
            aria-expanded={comparing}
            aria-controls="compare"
            onClick={() => setComparing((v) => !v)}
          >
            <FileDiff size={16} aria-hidden="true" />
            <span>
              Compare<span className="compare-word"> files</span>
            </span>
          </button>
          <label className="example-select">
            <span className="visually-hidden">Open an example</span>
            <select value={exampleId} onChange={(e) => e.target.value && openExample(e.target.value)}>
              <option value="" disabled>
                Examples
              </option>
              {EXAMPLE_IDS.map((id) => (
                <option key={id} value={id}>
                  {EXAMPLE_TITLES[id]}
                </option>
              ))}
            </select>
          </label>
        </div>
      </header>

      {comparing && (
        <div id="compare">
          <ComparePanel
            busy={busy}
            onClose={() => setComparing(false)}
            onReview={(head, base) => {
              setComparing(false)
              run(head, base, { kind: 'files', head: head.name, base: base ? base.name : null })
            }}
          />
        </div>
      )}

      <VerdictStrip
        report={report}
        source={source}
        status={status}
        error={error}
        onRunLive={() =>
          inputs &&
          source &&
          run(inputs.head, inputs.base, source.kind === 'example' ? { ...source, live: true } : source)
        }
      />

      <main className={`work${busy ? ' is-busy' : ''}`}>
        {report ? (
          <LabelList report={report} selected={selected} onSelect={select} busy={busy} />
        ) : (
          <section className="labels" aria-busy="true" />
        )}
        <aside className="inspector" ref={inspectorRef} aria-label="Inspector">
          <div className="tabs" role="tablist" aria-label="Inspector views">
            {(['evidence', 'comment'] as const).map((t) => (
              <button
                key={t}
                type="button"
                role="tab"
                id={`tab-${t}`}
                aria-selected={tab === t}
                aria-controls={`panel-${t}`}
                tabIndex={tab === t ? 0 : -1}
                onClick={() => setTab(t)}
                onKeyDown={(e) => {
                  if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
                    const next = t === 'evidence' ? 'comment' : 'evidence'
                    setTab(next)
                    document.getElementById(`tab-${next}`)?.focus()
                  }
                }}
              >
                {t === 'evidence' ? 'Evidence' : 'Review comment'}
              </button>
            ))}
          </div>
          <div ref={panelRef} className="tab-panel" role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`}>
            {tab === 'evidence' ? <Inspector change={current} /> : report && <CommentPanel report={report} />}
          </div>
        </aside>
      </main>
    </div>
  )
}
