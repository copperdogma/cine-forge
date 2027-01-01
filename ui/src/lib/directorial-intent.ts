import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { request } from './api/core'

export const importance = {
  unspecified: 'Open to change',
  preferred: 'Preferred',
  approved: 'Approved',
  cherished: 'Cherished',
  rejected: 'Rejected',
} as const

export interface Moment {
  cut_version: number
  start: number
  end: number
}

export interface ChoiceInput {
  subject: string
  intent: string
  reason: string
  strength: keyof typeof importance
  alternatives: string[]
  screening_note_id?: string | null
  screening_proposal_id?: string | null
  source_turn: string | null
  moment: Moment | null
}

export interface ChoiceView {
  id: string
  version: number
  choice: ChoiceInput
  locked: boolean
  active: boolean
  branch_of: string | null
  action: string
  media: string | null
  resolved: Moment | null
  status: 'project' | 'matched' | 'unresolved'
  overlaps: string[]
  speaker: string
  created_at: string
}

type Action = { action: 'lock' | 'unlock' | 'branch' | 'activate' | 'deactivate' }
  | { action: 'edit', choice: ChoiceInput }
  | { action: 'restore', restore_version: number }
export type Change = { create: ChoiceInput } | { row: ChoiceView, revision: Action }

function base(project: string) {
  return '/api/projects/' + encodeURIComponent(project) + '/directorial-intent'
}

export function useChoices(project: string, cut?: number) {
  return useQuery({
    queryKey: ['direction', project, 'choices', cut],
    queryFn: () => request<ChoiceView[]>(base(project) + (cut ? '?cut_version=' + cut : '')),
  })
}

export function useChoiceHistory(project: string, id: string) {
  return useQuery({
    queryKey: ['direction', project, 'history', id],
    queryFn: () => request<ChoiceView[]>(base(project) + '/' + id),
  })
}

export function useSaveDirection(project: string) {
  const client = useQueryClient()
  const refresh = () => client.invalidateQueries({ queryKey: ['direction', project] })
  return useMutation({
    mutationFn: (change: Change) => {
      const create = 'create' in change
      const path = base(project) + (create ? '' : '/' + change.row.id)
      const body = create ? change.create : {
        ...change.revision, expected_version: change.row.version,
      }
      return request<ChoiceView>(path, { method: 'POST', body: JSON.stringify(body) })
    },
    onSettled: refresh,
  })
}

export function timecode(seconds: number) {
  const ms = Math.round(seconds * 1000)
  return Math.floor(ms / 60000) + ':' + ((ms % 60000) / 1000).toFixed(3).padStart(6, '0')
}

export function scope(moment: Moment | null) {
  return moment
    ? 'Cut ' + moment.cut_version + ' · ' + timecode(moment.start) + '–' + timecode(moment.end)
    : 'Whole project'
}
