import { PenLine } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { commentPrompt, markdown, unsupportedClaims } from '../lib/comment'
import { GeminiError, generate, loadKey, saveKey } from '../lib/gemini'
import type { Report } from '../lib/types'
import { Copy } from './Copy'

export function CommentPanel({ report }: { report: Report }) {
  const table = markdown(report)
  const initial = loadKey()
  const [key, setKey] = useState(initial.key)
  const [remember, setRemember] = useState(initial.remembered)
  const [draft, setDraft] = useState('')
  const [error, setError] = useState('')
  const [running, setRunning] = useState(false)
  const abort = useRef<AbortController | null>(null)

  useEffect(() => {
    abort.current?.abort()
    setDraft('')
    setError('')
  }, [report])

  async function run() {
    if (!key.trim()) {
      setError('Paste a Gemini API key first. Get one free from Google AI Studio.')
      return
    }
    saveKey(key.trim(), remember)
    abort.current?.abort()
    abort.current = new AbortController()
    setRunning(true)
    setError('')
    setDraft('')
    try {
      await generate(key.trim(), commentPrompt(report), setDraft, abort.current.signal)
    } catch (e) {
      if ((e as Error).name !== 'AbortError') {
        setError(e instanceof GeminiError ? e.message : 'Gemini failed. Try again.')
      }
    } finally {
      setRunning(false)
    }
  }

  const extras = draft && !running ? unsupportedClaims(report, draft) : []

  return (
    <div className="comment">
      <section className="block-section">
        <div className="section-head">
          <h3>Comment for the pull request</h3>
          <Copy text={table} label="Copy Markdown" />
        </div>
        <pre className="markdown">{table}</pre>
        <p className="hint">
          The same table <code>graft diff --format markdown</code> prints in CI.
        </p>
      </section>

      <section className="block-section">
        <h3>Draft a written review with Gemini</h3>
        <p className="hint">
          Optional. Uses your own Gemini key, sent from this browser straight to Google; Graft never sees it.
          Gemini gets only the findings above, never the lockfile.
        </p>
        <div className="key-row">
          <label className="field">
            <span>Gemini API key</span>
            <input
              type="password"
              autoComplete="off"
              spellCheck={false}
              value={key}
              onChange={(e) => setKey(e.target.value)}
            />
          </label>
          <label className="check">
            <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />
            Remember on this device
          </label>
        </div>
        <button type="button" className="button" onClick={run} disabled={running}>
          <PenLine size={15} aria-hidden="true" />
          {running ? 'Drafting…' : draft ? 'Draft again' : 'Draft review'}
        </button>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {draft && (
          <div className="draft">
            <div className="section-head">
              <h4>Draft</h4>
              {!running && <Copy text={draft} label="Copy draft" />}
            </div>
            <div className="draft-text" aria-live="polite">
              {draft}
            </div>
            {extras.length > 0 && (
              <p className="warning">
                The draft mentions {extras.map((x) => `“${x}”`).join(', ')}, which Graft didn’t report. Remove{' '}
                {extras.length === 1 ? 'it' : 'them'} before posting.
              </p>
            )}
          </div>
        )}
      </section>
    </div>
  )
}
