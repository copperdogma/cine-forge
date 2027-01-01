import { request } from './api/core'
import type { ChoiceView } from './directorial-intent'
import type { ArtifactRef } from './types'

export type Slot = {
  index: number
  scene: string
  clip: string | null
  start: number
  end: number
  source: ArtifactRef
}

export type RevisionContext = {
  latest: number
  slots: Slot[]
  packs: string[]
  restore_version: number | null
}

export type RevisionRequest = {
  cut_version: number
  slot: number
  change: string
  target: 'crop' | 'references' | 'text'
  pack: string | null
  zoom: number
  center: number
  exact: string[]
  compatible: string[]
}

export type RevisionPlan = {
  request: RevisionRequest
  base: ArtifactRef
  slot: Slot
  shots: string[]
  choices: ChoiceView[]
  delivery: {
    renderer: string
    instructions: string
    inputs: unknown[]
    limitations: string[]
    blockers: string[]
    parameters: Record<string, string | number | boolean | null>
  }
  fingerprint: string
}

export type Candidate = {
  id: string
  plan: RevisionPlan
  video: ArtifactRef
  media: string
  digest: string
  cost_usd: number | null
  request_id: string | null
}

export type Verdict = 'preserved' | 'shifted' | 'missing' | 'unsure'
export type Answer = 'yes' | 'no' | 'unsure'

export type Review = {
  verdicts: Record<string, Verdict>
  improvement: Answer
  continuity: Answer
  accept: boolean
}

export type Reviewed = {
  candidate: string
  review: Review
  version: number
  cut_version: number | null
}

export type Trial = { candidate: Candidate, review: Reviewed | null }

export function revisionApi(project: string, cut: number) {
  const prefix = '/api/projects/' + encodeURIComponent(project) + '/render-revisions'
  const query = '?cut_version=' + cut
  function post<Result>(path: string, body: object) {
    return request<Result>(prefix + path, { method: 'POST', body: JSON.stringify(body) })
  }
  return {
    context: () => request<RevisionContext>(prefix + query),
    trials: () => request<Trial[]>(prefix + '/trials' + query),
    plan: (input: RevisionRequest) => post<RevisionPlan>('/plan', input),
    generate: (plan: RevisionPlan, allow: boolean) => post<Candidate>('/generate', {
      request: plan.request, fingerprint: plan.fingerprint, allow_provider: allow,
    }),
    review: (id: string, review: Review) => post<Reviewed>('/trials/' + id + '/review', review),
    restore: (previous: number) => post<ArtifactRef>('/restore', { cut_version: cut, previous }),
  }
}
