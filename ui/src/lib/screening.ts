import type { Moment } from './directorial-intent'
import { request } from './api/core'

export interface Note {
  id: string
  text: string
  moment: Moment
  visit: number
  elapsed_ms: number
  speaker: 'director' | 'assistant'
  source: 'typed' | 'microphone' | 'assistant'
  needsTime?: boolean
}

export interface Proposal {
  note_id: string
  kind: 'preserve' | 'change' | 'question' | 'withdrawn'
  subject: string
  intent: string
  reason: string
}

export interface Screening {
  notes: Note[]
  proposals: Proposal[]
}

export interface RecordOfScreening extends Screening {
  transcript_id: string
  created_at: string
  model: string | null
  frames: number
}

export type Purpose = 'ask' | 'review' | 'save'
const path = (project: string) => '/api/projects/' + encodeURIComponent(project) + '/screenings'

export function savedScreenings(project: string, version: number) {
  return request<RecordOfScreening[]>(path(project) + '?cut_version=' + version)
}

export function submitScreening(project: string, notes: Note[], purpose: Purpose, frames: boolean, proposals: Proposal[]) {
  return request<RecordOfScreening>(path(project), {
    method: 'POST',
    body: JSON.stringify({
      notes: notes.map(note => ({ ...note, needsTime: undefined })),
      purpose, proposals, include_frames: purpose !== 'save' && frames,
    }),
  })
}
