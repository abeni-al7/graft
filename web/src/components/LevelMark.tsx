import type { Level } from '../lib/types'

export const LEVEL_WORDS: Record<Level, string> = {
  block: 'Hold back',
  review: 'Needs a look',
  note: 'Note',
  good: 'Routine',
}

/** Severity by shape as well as colour: octagon for block, triangle for a
 *  look, a small dot for a note, nothing for routine. */
export function LevelMark({ level, size = 16 }: { level: Level; size?: number }) {
  if (level === 'good') return <span className="level-mark" style={{ width: size }} aria-hidden="true" />
  return (
    <svg
      className={`level-mark level-${level}`}
      width={size}
      height={size}
      viewBox="0 0 16 16"
      aria-hidden="true"
    >
      {level === 'block' && <polygon points="5,0.8 11,0.8 15.2,5 15.2,11 11,15.2 5,15.2 0.8,11 0.8,5" />}
      {level === 'review' && <polygon points="8,1.2 15.2,14.6 0.8,14.6" />}
      {level === 'note' && <circle cx="8" cy="8" r="3" />}
    </svg>
  )
}
