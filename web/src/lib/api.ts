import type { LockfileInput, Report } from './types'

const API = (import.meta.env.VITE_GRAFT_API as string | undefined)?.replace(/\/$/, '') ?? ''

export interface Progress {
  phase: 'registry' | 'advisories'
  done: number
  total: number
}

export class ReviewError extends Error {}

// Streams newline-delimited JSON events: progress while the registry is read,
// then one report or one error.
export async function requestReview(
  head: LockfileInput,
  base: LockfileInput | null,
  onProgress: (p: Progress) => void,
  signal?: AbortSignal,
): Promise<Report> {
  let response: Response
  try {
    response = await fetch(`${API}/api/reviews`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ head, base }),
      signal,
    })
  } catch (error) {
    if ((error as Error).name === 'AbortError') throw error
    throw new ReviewError(
      "Couldn't reach the Graft API. It sleeps when idle and takes up to a minute to wake; try again.",
    )
  }
  if (!response.ok || !response.body) {
    const body = await response.json().catch(() => null)
    throw new ReviewError(body?.error ?? `The Graft API answered ${response.status}.`)
  }

  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffered = ''
  for (;;) {
    const { value, done } = await reader.read()
    if (value) buffered += value
    let newline: number
    while ((newline = buffered.indexOf('\n')) >= 0) {
      const line = buffered.slice(0, newline)
      buffered = buffered.slice(newline + 1)
      if (!line.trim()) continue
      const event = JSON.parse(line)
      if (event.type === 'progress') onProgress(event)
      else if (event.type === 'report') return event.report as Report
      else if (event.type === 'error') throw new ReviewError(event.message)
    }
    if (done) break
  }
  throw new ReviewError('The review stopped before it finished. Try again.')
}
