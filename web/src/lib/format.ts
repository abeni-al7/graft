import type { Change } from './types'

export function versions(c: Change): string {
  if (c.kind === 'upgraded' || c.kind === 'downgraded') return `${c.before} → ${c.after}`
  if (c.kind === 'removed') return `${c.before}`
  return `${c.after}`
}

export const KIND_WORDS: Record<Change['kind'], string> = {
  added: 'New',
  upgraded: 'Upgraded',
  downgraded: 'Downgraded',
  removed: 'Removed',
}

const DATE = new Intl.DateTimeFormat('en-GB', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  timeZone: 'UTC',
})
const DATE_TIME = new Intl.DateTimeFormat('en-GB', {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
  timeZone: 'UTC',
})

export function date(iso: string | null | undefined): string {
  if (!iso) return 'unknown'
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? 'unknown' : DATE.format(d)
}

export function dateTime(iso: string | null | undefined): string {
  if (!iso) return 'unknown'
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? 'unknown' : `${DATE_TIME.format(d)} UTC`
}

export function plural(n: number, one: string, many = `${one}s`): string {
  return `${n} ${n === 1 ? one : many}`
}

export function hijackLine(reasons: string[]): string {
  const joined = reasons.map((r) => r[0]!.toLowerCase() + r.slice(1)).join('; ')
  return `Matches the pattern of a hijacked release: ${joined}.`
}

export function scripts(s: Record<string, string> | undefined): string {
  const entries = Object.entries(s ?? {})
  return entries.length ? entries.map(([k, v]) => `${k}: ${v}`).join('\n') : 'none'
}

const TIME = new Intl.DateTimeFormat('en-GB', { hour: '2-digit', minute: '2-digit' })

export function time(iso: string | null | undefined): string {
  if (!iso) return 'an unknown time'
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? 'an unknown time' : TIME.format(d)
}
