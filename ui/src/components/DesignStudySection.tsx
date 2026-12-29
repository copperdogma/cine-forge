import { compositionInputs, studyDraft, studyModels, type StudyDraft } from '@/lib/design-study-draft'
import { useEffect, useId, useRef, useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { Badge } from '@/components/ui/badge'
import { CompositionBar } from '@/components/CompositionBar'
import { ContactSheetRow } from '@/components/ContactSheetRow'
import { ProductionFormatModal } from '@/components/ProductionFormatModal'
import {
  getDesignStudy,
  getDesignStudyImageUrl,
  generateDesignStudy,
  decideDesignStudy,
  updateProjectSettings,
} from '@/lib/api'
import { getDesignStudyRoundStatus, isDesignStudyRoundActive } from '@/lib/design-study-status'
import { useProject } from '@/lib/hooks'
import type {
  DesignStudyImage,
  DesignStudyRound,
  DesignStudyEntityType,
  ImageDecision,
} from '@/lib/api'
import type { ProductionFormat, ProjectSummary } from '@/lib/types'

interface Props {
  projectId: string
  entityId: string
  entityType: DesignStudyEntityType
}

type FilterMode = 'all' | 'selected' | 'favorites' | 'rejected'

const FILTER_LABELS: Record<FilterMode, string> = {
  all: 'All',
  selected: 'Selected',
  favorites: 'Favorites',
  rejected: 'Rejected',
}

function filterImages(images: DesignStudyImage[], mode: FilterMode): DesignStudyImage[] {
  if (mode === 'all') return images
  if (mode === 'selected') return images.filter(i => i.decision === 'selected_final')
  if (mode === 'favorites') return images.filter(i => i.decision === 'favorite')
  if (mode === 'rejected') return images.filter(i => i.decision === 'rejected')
  return images
}

export function DesignStudySection(props: Props) {
  return <StudyEditor key={JSON.stringify([props.projectId, props.entityType, props.entityId])} {...props} />
}

function StudyEditor({ projectId, entityId, entityType }: Props) {
  const editorId = useId()
  const queryClient = useQueryClient()
  const { data: project, isLoading: projectLoading } = useProject(projectId)
  const [draft, setDraft] = useState(() => studyDraft())
  const [dirty, setDirty] = useState(false)
  const [filter, setFilter] = useState<FilterMode>('all')
  const { directive, positiveRefs, negativeRefs, count, model } = draft
  function edit(change: Partial<StudyDraft>) {
    setDraft(current => ({ ...current, ...change }))
    setDirty(true)
    if (generateMutation.isError) generateMutation.reset()
  }
  const [formatModalOpen, setFormatModalOpen] = useState(false)
  const [expandedRoundNumber, setExpandedRoundNumber] = useState<number | null>(null)

  const { data: state, isLoading } = useQuery({
    queryKey: ['design-study', projectId, entityId],
    queryFn: () => getDesignStudy(projectId, entityId),
  })

  const latestSeedImage = state
    ? [...state.rounds]
        .reverse()
        .flatMap(r => [...r.images].reverse())
        .find(img => img.decision === 'seed_for_variants')
    : undefined
  const roundsNewestFirst: DesignStudyRound[] = state ? [...state.rounds].reverse() : []
  const hasGeneratingRound = roundsNewestFirst.some(isDesignStudyRoundActive)
  const latestRound = roundsNewestFirst[0]
  const activeRoundNumber =
    expandedRoundNumber !== null
    && roundsNewestFirst.some(round => round.round_number === expandedRoundNumber)
      ? expandedRoundNumber
      : latestRound?.round_number ?? null
  const allImages: DesignStudyImage[] = roundsNewestFirst.flatMap(round => round.images)
  const imageByFilename = new Map(allImages.map(image => [image.filename, image]))
  const latest = latestSeedImage?.filename ?? null
  const { inputs, errors, seed } = compositionInputs(draft, latest)
  const [missing, setMissing] = useState<string[]>([])
  const chip = (filename: string) => ({
    filename,
    label: formatCompositionRefLabel(imageByFilename.get(filename), filename),
    url: getDesignStudyImageUrl(projectId, entityId, filename),
  })
  const names = new Set([...positiveRefs, ...negativeRefs])
  if (seed !== null) names.add(seed)
  for (const name of names) {
    if (!imageByFilename.has(name) || missing.includes(name)) {
      errors.push(`Missing image: ${name}. Remove or replace it.`)
    }
  }

  const submitting = useRef(false)
  function submitRound() {
    // A second activation can arrive before React paints the disabled button.
    if (submitting.current || hasGeneratingRound || errors.length) return
    submitting.current = true
    generateMutation.mutate(undefined, { onSettled: () => { submitting.current = false } })
  }

  const generateMutation = useMutation({
    mutationFn: () => {
      if (errors.length) throw new Error(errors.join(' '))
      return generateDesignStudy(projectId, entityId, { entity_type: entityType, ...inputs })
    },
    onSuccess: (updated) => {
      queryClient.setQueryData(['design-study', projectId, entityId], updated)
      setDraft({ ...studyDraft(), model, count, seed: draft.seed === undefined ? undefined : null })
      setDirty(false)
      setMissing([])
      setExpandedRoundNumber(updated.rounds[updated.rounds.length - 1]?.round_number ?? null)
    },
    onSettled: async () => {
      await queryClient.invalidateQueries({ queryKey: ['design-study', projectId, entityId] })
    },
  })

  useEffect(() => {
    if (!generateMutation.isPending && !hasGeneratingRound) {
      return undefined
    }
    const interval = window.setInterval(() => {
      void queryClient.invalidateQueries({ queryKey: ['design-study', projectId, entityId] })
    }, 1500)
    return () => window.clearInterval(interval)
  }, [entityId, generateMutation.isPending, hasGeneratingRound, projectId, queryClient])

  const saveFormatMutation = useMutation({
    mutationFn: (format: ProductionFormat) =>
      updateProjectSettings(projectId, { production_format: format }),
    onSuccess: (updatedProject) => {
      queryClient.setQueryData<ProjectSummary>(['projects', projectId], updatedProject)
      queryClient.invalidateQueries({ queryKey: ['projects'] })
    },
    onError: (error) => {
      const message = error instanceof Error ? error.message : 'Failed to save visual medium'
      toast.error(message)
    },
  })

  const decideMutation = useMutation({
    mutationFn: ({ filename, decision, guidance: g }: { filename: string; decision: ImageDecision; guidance?: string }) =>
      decideDesignStudy(projectId, entityId, { filename, decision, guidance: g ?? null }),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['design-study', projectId, entityId] }),
        queryClient.invalidateQueries({ queryKey: ['projects', projectId, 'preferences', 'profile'] }),
      ])
    },
  })

  function handleDecide(filename: string, decision: ImageDecision, g?: string) {
    decideMutation.mutate({ filename, decision, guidance: g })
  }

  function handleComposeRef(filename: string, polarity: 'positive' | 'negative') {
    const addPositive = polarity === 'positive' && !positiveRefs.includes(filename)
    const addNegative = polarity === 'negative' && !negativeRefs.includes(filename)
    edit({
      positiveRefs: addPositive ? [...positiveRefs, filename] : positiveRefs.filter(n => n !== filename),
      negativeRefs: addNegative ? [...negativeRefs, filename] : negativeRefs.filter(n => n !== filename),
    })
  }

  function replaceDraft(round?: DesignStudyRound, full = false) {
    if (dirty && !window.confirm('Replace your unsaved draft? Cancel to keep your changes.')) return
    setDraft(round ? studyDraft(round, full) : { ...studyDraft(), seed: null })
    setMissing([])
    setDirty(Boolean(round))
    generateMutation.reset()
    setExpandedRoundNumber(round?.round_number ?? latestRound?.round_number ?? null)
    requestAnimationFrame(() => {
      const editor = document.getElementById(editorId)
      editor?.querySelector('textarea')?.focus({ preventScroll: true })
      editor?.scrollIntoView({ block: 'center' })
    })
  }

  async function handleFormatSelect(format: ProductionFormat) {
    try {
      await saveFormatMutation.mutateAsync(format)
      setFormatModalOpen(false)
      submitRound()
    } catch {
      // Error surfaced through mutation state; keep modal open for retry.
    }
  }

  function handleGenerateClick() {
    if (!project?.production_format) {
      setFormatModalOpen(true)
      return
    }
    submitRound()
  }

  const generationLabel = saveFormatMutation.isPending ? 'Saving format…' : 'Generating…'
  const generationError = generateMutation.isError
    ? generateMutation.error instanceof Error
      ? `Generation failed: ${generateMutation.error.message}`
      : 'Generation failed: Unknown error'
    : null
  const busy = generateMutation.isPending || saveFormatMutation.isPending
  const editor = (
    <CompositionBar
      id={editorId}
      allowSticky={roundsNewestFirst.some(round =>
        round.round_number === activeRoundNumber && getDesignStudyRoundStatus(round) === 'completed'
      )}
      source={draft.source}
      directive={directive}
      positiveRefs={positiveRefs.map(chip)}
      negativeRefs={negativeRefs.map(chip)}
      count={count}
      model={model}
      models={studyModels}
      canGenerate={!projectLoading && !decideMutation.isPending && !hasGeneratingRound && !errors.length}
      isGenerating={busy}
      generationLabel={generationLabel}
      errorMessage={errors.join(' ') || generationError}
      seed={seed !== null ? chip(seed) : null}
      latest={latest}
      onSeedChange={value => edit({ seed: value })}
      onMissing={name => setMissing(old => old.includes(name) ? old : [...old, name])}
      onReset={() => replaceDraft()}
      onDirectiveChange={value => edit({ directive: value })}
      onCountChange={value => edit({ count: value })}
      onModelChange={value => edit({ model: value })}
      onRemoveRef={handleComposeRef}
      onGenerate={handleGenerateClick}
    />
  )
  const visibleRounds = roundsNewestFirst.filter(round => {
    if (getDesignStudyRoundStatus(round) !== 'completed') {
      return true
    }
    if (round.round_number === activeRoundNumber) {
      return true
    }
    return filterImages(round.images, filter).length > 0
  })

  return (
    <fieldset disabled={busy} className="min-w-0 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="font-semibold text-sm">Design Study</h3>
          <p className="text-xs text-muted-foreground">
            Generate concept art for this {entityType}
          </p>
        </div>
        {state && allImages.length > 0 && (
          <Badge variant="outline" className="text-xs">
            {allImages.length} image{allImages.length !== 1 ? 's' : ''}
          </Badge>
        )}
      </div>

      {isLoading && (
        <div className="grid gap-3">
          {[0, 1].map(i => (
            <div key={i} className="rounded-lg border bg-muted animate-pulse h-48" />
          ))}
        </div>
      )}

      {allImages.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {(Object.keys(FILTER_LABELS) as FilterMode[]).map(mode => (
            <button
              key={mode}
              type="button"
              onClick={() => setFilter(mode)}
              className={`px-2.5 py-1 rounded text-xs border transition-colors ${
                filter === mode
                  ? 'bg-primary text-primary-foreground border-primary'
                  : 'bg-background border-border hover:bg-muted text-muted-foreground'
              }`}
            >
              {FILTER_LABELS[mode]}
            </button>
          ))}
        </div>
      )}

      {!isLoading && visibleRounds.length > 0 && (
        <div className="space-y-4">
          {visibleRounds.map(round => {
            const expanded = round.round_number === activeRoundNumber
            return (
              <div key={round.round_number} className="space-y-3">
                <ContactSheetRow
                  round={round}
                  images={filterImages(round.images, filter)}
                  projectId={projectId}
                  entityId={entityId}
                  expanded={expanded}
                  isLatest={round.round_number === latestRound?.round_number}
                  isDeciding={decideMutation.isPending || hasGeneratingRound}
                  positiveRefs={positiveRefs}
                  negativeRefs={negativeRefs}
                  onExpand={() => setExpandedRoundNumber(round.round_number)}
                  onReuse={replaceDraft}
                  onDecide={handleDecide}
                  onComposeRef={handleComposeRef}
                />
                {expanded && editor}
              </div>
            )
          })}
        </div>
      )}

      {!isLoading && !state && (
        <div className="space-y-3">
          <p className="py-1 text-center text-xs text-muted-foreground">
            No design study yet. Generate the first image to start the contact-sheet loop.
          </p>
          {editor}
        </div>
      )}

      <ProductionFormatModal
        open={formatModalOpen}
        onOpenChange={setFormatModalOpen}
        selectedFormat={project?.production_format ?? null}
        pending={saveFormatMutation.isPending}
        title="Choose a visual medium before generating"
        description="This one project-wide choice sets the base visual medium for image generation. You can refine it later from Intent & Mood."
        onSelect={handleFormatSelect}
        onSkip={() => {
          setFormatModalOpen(false)
          submitRound()
        }}
      />
    </fieldset>
  )
}

function formatCompositionRefLabel(
  image: DesignStudyImage | undefined,
  filename: string,
): string {
  if (!image) {
    return filename
  }
  return `R${image.round_number} · ${filename}`
}
