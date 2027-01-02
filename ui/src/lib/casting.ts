import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { request } from './api/core'
import type { ArtifactRef } from './types'

export interface ReadLine {
  id: string
  scene: ArtifactRef
  index: number
  speaker: string
  text: string
  original: string
  hint: string
  status: 'spoken' | 'review' | 'action'
}

export interface ReadScene {
  id: string
  heading: string
  ref: ArtifactRef
  lines: ReadLine[]
}

export interface Recording {
  id: string
  label: string
  media: string
  source: ArtifactRef
  duration: number | null
}

export type Verdict = 'accept' | 'reject' | 'unsure'

export interface AuditionReview {
  transcript: string
  words: Verdict
  technical: Verdict
  plausible: Verdict
  evidence: string
  receipts: Array<{
    model: string
    request_id: string
    usage: Record<string, unknown>
    cost_usd: number
  }>
  reference_take_id: string | null
  warnings: string[]
  retry_reason: string | null
  prior_cost_usd: number | null
}

export interface Take {
  review: AuditionReview | null
  id: string
  line: ReadLine
  voice: string
  direction: string
  media: string
  duration: number
  digest: string
  model: string
  rights: string
  temporary: boolean
  cost_usd: number | null
  request_id: string | null
  prompt: string
  usage: Record<string, unknown>
  source: ArtifactRef | null
}

export type Correction = { speaker: string, text: string, action: boolean }

export interface ReadBook {
  timeline: ArtifactRef | null
  scenes: ReadScene[]
  cast: {
    version: number
    voices: Record<string, string>
    selected: Record<string, string>
    corrections: Record<string, Correction>
  }
  takes: Take[]
  recordings: Recording[]
  voices: string[]
  model: string
  configured: boolean
  price_per_minute: number
  price_per_million_text: number
  stale: string[]
}

export type CastingEdit =
  | { action: 'cast', speaker: string, voice: string }
  | { action: 'select', line_id: string, take_id: string }
  | { action: 'clear', line_id: string }
  | { action: 'correct', line_id: string, correction: Correction }
  | { action: 'restore', restore_version: number }

export interface Audition {
  line_id: string
  voice: string
  direction: string
  recording_id?: string
  rights?: string
  allow_provider: boolean
  allow_retry?: boolean
  temporary: boolean
}

export function selectedTake(book: ReadBook, line: ReadLine) {
  const id = book.cast.selected[line.id]
  if (!id || book.stale.includes(line.id) || line.status !== 'spoken') return
  return book.takes.find(t => t.id === id && matches(t, line))
}

export function matches(take: Take, line: ReadLine) {
  return take.line.id === line.id && take.line.speaker === line.speaker && take.line.text === line.text
}

export function useCasting(projectId: string) {
  const client = useQueryClient()
  const key = ['casting', projectId]
  const base = '/api/projects/' + encodeURIComponent(projectId) + '/casting'
  const book = useQuery({ queryKey: key, queryFn: () => request<ReadBook>(base), enabled: !!projectId })
  function post<T>(path: string, change: Audition | CastingEdit) {
    const payload = { ...change, expected_version: book.data?.cast.version }
    return request<T>(base + path, { method: 'POST', body: JSON.stringify(payload) })
  }
  function onError(error: Error) {
    toast.error(error.message)
    void client.invalidateQueries({ queryKey: key })
  }
  const edit = useMutation({
    mutationFn: (change: CastingEdit) => post<ReadBook>('/edit', change),
    onSuccess: result => client.setQueryData(key, result),
    onError,
  })
  const audition = useMutation({
    mutationFn: (input: Audition) => post<Take>('/takes', input),
    onSuccess: async take => {
      await client.invalidateQueries({ queryKey: key })
      const review = take.review
      if (review && (review.warnings.length || [review.words, review.technical, review.plausible].some(v => v !== 'accept'))) {
        toast.warning('Take ready. Check the listening notes before choosing.')
      } else {
        toast.success('Take ready to audition')
      }
    },
    onError,
  })
  return { book, edit, audition, busy: edit.isPending || audition.isPending }
}

export type Casting = ReturnType<typeof useCasting>
