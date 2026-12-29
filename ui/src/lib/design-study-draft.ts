import type { DesignStudyRound, GenerateDesignStudyParams } from './api/design-study'

export const studyModels = [
  { id: 'gemini-nano-banana-2.1', label: 'Nano Banana 2.1' },
  { id: 'imagen-4.0-generate-001', label: 'Imagen 4' },
  { id: 'gpt-image-1', label: 'GPT-Image' },
]
export const studyCounts = [1, 2, 4, 8] as const

export interface StudyDraft {
  source: number | null
  directive: string
  positiveRefs: string[]
  negativeRefs: string[]
  // undefined follows the current decision. null explicitly disables it.
  seed: string | null | undefined
  model: string
  count: number
}

export function studyDraft(round?: DesignStudyRound, full = false): StudyDraft {
  return {
    source: round?.round_number ?? null,
    directive: round?.directive ?? '',
    positiveRefs: full ? [...(round?.positive_refs ?? [])] : [],
    negativeRefs: full ? [...(round?.negative_refs ?? [])] : [],
    seed: round ? (full ? round.seed_image_filename ?? null : null) : undefined,
    model: round ? round.model : studyModels[0].id,
    count: round ? round.count : 1,
  }
}

export function compositionInputs(draft: StudyDraft, latest: string | null) {
  const count = studyCounts.find(value => value === draft.count)
  const seed = draft.seed === undefined ? latest : draft.seed
  const errors: string[] = []
  if (!count) errors.push(`Unsupported count (${draft.count}). Choose an image count.`)
  if (!studyModels.some(option => option.id === draft.model)) {
    errors.push(`Unavailable model (${draft.model}). Choose another model.`)
  }
  const inputs: Omit<GenerateDesignStudyParams, 'entity_type'> = {
    count, model: draft.model, directive: draft.directive.trim() || null,
    positive_refs: draft.positiveRefs, negative_refs: draft.negativeRefs,
    seed_image_filename: seed,
  }
  return { inputs, errors, seed }
}
