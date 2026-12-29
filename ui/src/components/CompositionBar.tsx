import { useEffect, useRef, useState } from 'react'
import { Loader2, Minus, Plus, Wand2, X } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { studyCounts } from '@/lib/design-study-draft'
import { cn } from '@/lib/utils'

type CompositionRefPolarity = 'positive' | 'negative'

type ModelOption = {
  id: string
  label: string
}

type CompositionRefChip = {
  url: string
  filename: string
  label: string
}

interface Props {
  directive: string
  positiveRefs: CompositionRefChip[]
  negativeRefs: CompositionRefChip[]
  count: number
  model: string
  models: ModelOption[]
  canGenerate: boolean
  isGenerating: boolean
  generationLabel: string
  errorMessage?: string | null
  allowSticky: boolean
  id: string
  source: number | null
  seed: CompositionRefChip | null
  latest: string | null
  onMissing: (name: string) => void
  onReset: () => void
  onDirectiveChange: (value: string) => void
  onCountChange: (count: 1 | 2 | 4 | 8) => void
  onModelChange: (model: string) => void
  onRemoveRef: (filename: string, polarity: CompositionRefPolarity) => void
  onSeedChange: (name: string | null) => void
  onGenerate: () => void
}

function RefChip({
  chip,
  onMissing,
  polarity,
  onRemove,
}: {
  onMissing: Props['onMissing']
  chip: CompositionRefChip
  polarity: CompositionRefPolarity | 'seed'
  onRemove: () => void
}) {
  const tone = {
    positive: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-900 dark:text-emerald-200',
    negative: 'border-red-500/30 bg-red-500/10 text-red-900 dark:text-red-200',
    seed: 'border-sky-500/30 bg-sky-500/10 text-sky-900 dark:text-sky-200',
  }
  return (
    <span
      className={cn(
        'inline-flex max-w-full items-center gap-1 rounded-full border px-2 py-1 text-[11px]',
        tone[polarity],
      )}
    >
      {polarity === 'positive' && <Plus className="size-4 shrink-0" />}
      {polarity === 'negative' && <Minus className="size-4 shrink-0" />}
      <img src={chip.url} alt="" className="size-9 rounded-full object-cover" onError={() => onMissing(chip.filename)} />
      <span className="truncate">{chip.label}</span>
      <button
        type="button"
        className="rounded-full p-1.5 transition-colors hover:bg-black/10"
        onClick={onRemove}
        aria-label={`Remove ${polarity} ${chip.label}`}
      >
        <X className="h-3 w-3" />
      </button>
    </span>
  )
}

function usePanelPlacement() {
  const panel = useRef<HTMLDivElement>(null)
  const [fits, setFits] = useState(false)
  useEffect(() => {
    const element = panel.current
    if (!element) return
    const measure = () => {
      const height = window.visualViewport?.height ?? window.innerHeight
      // Leave at least one image and its decision controls in view.
      setFits(element.offsetHeight <= Math.min(height * 0.6, height - 360))
    }
    const observer = new ResizeObserver(measure)
    observer.observe(element)
    window.addEventListener('resize', measure)
    window.visualViewport?.addEventListener('resize', measure)
    return () => {
      observer.disconnect()
      window.removeEventListener('resize', measure)
      window.visualViewport?.removeEventListener('resize', measure)
    }
  }, [])
  return { panel, fits }
}

export function CompositionBar(props: Props) {
  const { panel, fits } = usePanelPlacement()
  const {
    id, source, directive, positiveRefs, negativeRefs, isGenerating, generationLabel,
    errorMessage, seed, latest, onRemoveRef, onMissing, onReset, onDirectiveChange,
    onSeedChange, onGenerate, canGenerate,
  } = props
  return (
    <div
      id={id}
      ref={panel}
      className={cn(
        'rounded-xl border border-border/70 bg-card p-3 shadow-sm',
        props.allowSticky && fits && 'md:sticky md:bottom-3 md:z-20 md:shadow-xl',
      )}
    >
      <div className="space-y-3">
        <div className="flex flex-wrap items-center gap-2">
          <h4 className="text-sm font-semibold">Next round</h4>
          {source !== null && <Badge variant="outline">From round {source}</Badge>}
          <Button type="button" variant="ghost" size="sm" className="ml-auto" onClick={onReset}>
            Start fresh
          </Button>
        </div>
        <p className="text-xs text-muted-foreground">
          References guide the prompt. Seeds request variations. No images are sent.
          Current settings and preferences may change the result.
        </p>
        <div className="space-y-2 rounded-lg border border-border/60 bg-muted/20 p-3">
          <div className="flex flex-wrap gap-2">
            {positiveRefs.map(chip => (
              <RefChip
                key={`positive-${chip.filename}`}
                chip={chip}
                polarity="positive"
                onMissing={onMissing}
                onRemove={() => onRemoveRef(chip.filename, 'positive')}
              />
            ))}
            {negativeRefs.map(chip => (
              <RefChip
                key={`negative-${chip.filename}`}
                chip={chip}
                polarity="negative"
                onMissing={onMissing}
                onRemove={() => onRemoveRef(chip.filename, 'negative')}
              />
            ))}
            {positiveRefs.length === 0 && negativeRefs.length === 0 && (
              <p className="text-xs text-muted-foreground">
                No composition refs yet. Use the image card ref buttons to stage them here.
              </p>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span>Seed</span>
            {seed ? (
              <RefChip chip={seed} polarity="seed" onMissing={onMissing} onRemove={() => onSeedChange(null)} />
            ) : <span className="text-muted-foreground">None</span>}
            {latest && latest !== seed?.filename && (
              <Button type="button" size="sm" variant="outline" onClick={() => onSeedChange(latest)}>
                Use latest seed
              </Button>
            )}
          </div>
        </div>

        <Textarea
          aria-label="Next round directive"
          placeholder="Directive for the next round — e.g. 'older, harsher silhouette, less polished wardrobe'"
          value={directive}
          onChange={event => onDirectiveChange(event.target.value)}
          className="min-h-20 resize-none text-sm"
        />

        <div className="flex flex-wrap items-end justify-between gap-3">
          <GenerationOptions {...props} />
          <Button
            size="sm"
            className="min-w-28 flex-1 justify-center"
            disabled={!canGenerate || isGenerating}
            onClick={onGenerate}
          >
            {isGenerating ? (
              <>
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
                {generationLabel}
              </>
            ) : (
              <>
                <Wand2 className="h-3.5 w-3.5" />
                Generate
              </>
            )}
          </Button>
        </div>

        {errorMessage && <p role="alert" className="break-words text-xs text-destructive">{errorMessage}</p>}
      </div>
    </div>
  )
}

function GenerationOptions({ count, model, models, onCountChange, onModelChange }: Props) {
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        {studyCounts.map(option => (
          <button
            key={option}
            type="button"
            aria-pressed={count === option}
            onClick={() => onCountChange(option)}
            className={cn(
              'h-7 w-7 rounded border text-xs transition-colors',
              count === option
                ? 'border-primary bg-primary text-primary-foreground'
                : 'border-border bg-background text-muted-foreground hover:bg-muted',
            )}
          >
            {option}
          </button>
        ))}
        <span className="text-xs text-muted-foreground">
          image{count !== 1 ? 's' : ''}
        </span>
      </div>
      <div className="flex flex-wrap items-center gap-1.5">
        {models.map(option => (
          <button
            key={option.id}
            type="button"
            aria-pressed={model === option.id}
            onClick={() => onModelChange(option.id)}
            className={cn(
              'rounded border px-2 py-1 text-xs transition-colors',
              model === option.id
                ? 'border-primary bg-primary text-primary-foreground'
                : 'border-border bg-background text-muted-foreground hover:bg-muted',
            )}
          >
            {option.label}
          </button>
        ))}
      </div>
    </div>
  )
}
