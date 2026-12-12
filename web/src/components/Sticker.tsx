import {
  BadgeX,
  Hourglass,
  PackageX,
  ShieldExclamationPoint,
  SquareTerminal,
  UserRoundPen,
  type LucideIcon,
} from 'lucide-react'
import type { Cell, Change, Level, Signal } from '../lib/types'

export const CELL_ICON: Record<Cell, LucideIcon> = {
  advisory: ShieldExclamationPoint,
  script: SquareTerminal,
  publisher: UserRoundPen,
  provenance: BadgeX,
  age: Hourglass,
  origin: PackageX,
}

export const CELL_SHORT: Record<Cell, string> = {
  advisory: 'Adv.',
  script: 'Script',
  publisher: 'Publ.',
  provenance: 'Prov.',
  age: 'Age',
  origin: 'Origin',
}

export const CELL_WORDS: Record<Cell, string> = {
  advisory: 'Advisory',
  script: 'Script',
  publisher: 'Publisher',
  provenance: 'Provenance',
  age: 'Age',
  origin: 'Origin',
}

const RANK: Level[] = ['good', 'note', 'review', 'block']

export function cellLevel(change: Change, cell: Cell): Level | null {
  const levels = change.signals.filter((s) => s.cell === cell).map((s) => s.level)
  if (!levels.length) return null
  return levels.reduce((a, b) => (RANK.indexOf(b) > RANK.indexOf(a) ? b : a))
}

/** One fixed cell of the sticker column: filled when the check fired,
 *  hollow when it ran and found nothing, a dash when it couldn't run. */
export function CellMark({ change, cell }: { change: Change; cell: Cell }) {
  const state = change.cells[cell]
  const Icon = CELL_ICON[cell]
  if (state === 'unchecked' || change.kind === 'removed') {
    return <span className="cell cell-none" aria-hidden="true" />
  }
  if (state === 'clear') {
    return (
      <span className="cell cell-clear" aria-hidden="true">
        <span className="sticker-hollow" />
      </span>
    )
  }
  const blocking = cellLevel(change, cell) === 'block' || (change.blocking ?? []).includes(cell)
  return (
    <span className="cell" aria-hidden="true">
      <span className={`sticker sticker-${cell}${blocking ? ' sticker-blocking' : ''}`}>
        <Icon size={14} strokeWidth={2.25} />
      </span>
    </span>
  )
}

/** A full auxiliary label: pictogram and words, for the inspector. */
export function Sticker({ signal }: { signal: Signal }) {
  const cell = signal.cell === 'other' ? null : signal.cell
  const Icon = cell ? CELL_ICON[cell] : null
  const tone = signal.level === 'block' ? 'blocking' : (cell ?? 'plain')
  // A note is printed on white with a coloured edge; only review and block
  // levels get the full colour, so routine labels stay quiet.
  const quiet = signal.level === 'note' || signal.level === 'good'
  return (
    <span className={`sticker-label sticker-${tone}${quiet ? ' is-note' : ''}`}>
      {Icon && (
        <span className="pict">
          <Icon size={15} strokeWidth={2.25} aria-hidden="true" />
        </span>
      )}
      <span className="words">{signal.title}</span>
    </span>
  )
}
