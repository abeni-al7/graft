import { FileUp, X } from 'lucide-react'
import { useState, type DragEvent } from 'react'
import type { LockfileInput } from '../lib/types'

interface Props {
  onReview: (head: LockfileInput, base: LockfileInput | null) => void
  onClose: () => void
  busy: boolean
}

export function ComparePanel({ onReview, onClose, busy }: Props) {
  const [base, setBase] = useState<LockfileInput | null>(null)
  const [head, setHead] = useState<LockfileInput | null>(null)

  return (
    <section className="compare" aria-labelledby="compare-title">
      <div className="compare-head">
        <h2 id="compare-title">Compare two lockfiles</h2>
        <button type="button" className="icon-button" onClick={onClose} aria-label="Close">
          <X size={18} aria-hidden="true" />
        </button>
      </div>
      <p className="hint">
        package-lock.json, pnpm-lock.yaml or yarn.lock. Leave the first one empty to check every package in a
        single lockfile.
      </p>
      <div className="drops">
        <Drop label="Before the change" optional value={base} onChange={setBase} />
        <Drop label="After the change" value={head} onChange={setHead} />
      </div>
      <button
        type="button"
        className="button button-primary"
        disabled={!head || busy}
        onClick={() => head && onReview(head, base)}
      >
        {base ? 'Review the change' : 'Check this lockfile'}
      </button>
    </section>
  )
}

function Drop({
  label,
  optional,
  value,
  onChange,
}: {
  label: string
  optional?: boolean
  value: LockfileInput | null
  onChange: (v: LockfileInput | null) => void
}) {
  const [over, setOver] = useState(false)
  const [pasting, setPasting] = useState(false)

  async function take(file: File | undefined) {
    if (file) onChange({ name: file.name, text: await file.text() })
  }

  return (
    <div
      className={`drop${over ? ' is-over' : ''}${value ? ' is-filled' : ''}`}
      onDragOver={(e: DragEvent) => {
        e.preventDefault()
        setOver(true)
      }}
      onDragLeave={() => setOver(false)}
      onDrop={(e: DragEvent) => {
        e.preventDefault()
        setOver(false)
        take(e.dataTransfer.files[0])
      }}
    >
      <span className="drop-label">
        {label}
        {optional && <span className="optional"> (optional)</span>}
      </span>
      {value ? (
        <div className="drop-file">
          <span>{value.name}</span>
          <span className="drop-size">{Math.max(1, Math.round(value.text.length / 1024))} KB</span>
          <button type="button" className="link" onClick={() => onChange(null)}>
            Remove
          </button>
        </div>
      ) : pasting ? (
        <textarea
          aria-label={`${label}: paste the lockfile`}
          placeholder="Paste the lockfile here"
          onChange={(e) => onChange(e.target.value.trim() ? { name: '', text: e.target.value } : null)}
        />
      ) : (
        <div className="drop-actions">
          <label className="button">
            <FileUp size={15} aria-hidden="true" />
            Choose file
            <input type="file" className="visually-hidden" onChange={(e) => take(e.target.files?.[0])} />
          </label>
          <span>or drop it here, or</span>
          <button type="button" className="link" onClick={() => setPasting(true)}>
            paste it
          </button>
        </div>
      )}
    </div>
  )
}
