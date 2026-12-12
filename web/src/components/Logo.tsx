// A dispensing label with one auxiliary sticker on its edge.
export function Logo() {
  return (
    <svg className="logo" width="26" height="26" viewBox="0 0 26 26" aria-hidden="true">
      <rect x="2" y="5" width="19" height="16" rx="2" fill="var(--rail-ink)" />
      <rect x="5" y="9" width="10" height="2" rx="1" fill="var(--rail)" />
      <rect x="5" y="13" width="7" height="2" rx="1" fill="var(--rail)" />
      <rect x="14" y="14" width="10" height="7" rx="3.5" fill="var(--age)" />
    </svg>
  )
}
