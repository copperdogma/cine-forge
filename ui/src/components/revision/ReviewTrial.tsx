import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { useMutation } from '@tanstack/react-query'
import { BookmarkPlus, Maximize2, Minimize2 } from 'lucide-react'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { MomentEditor } from '@/components/intent/MomentEditor'
import { getAssetFileUrl } from '@/lib/api'
import { scope, useSaveDirection, type ChoiceInput } from '@/lib/directorial-intent'
import { revisionApi, type Answer, type Review, type Reviewed, type Trial, type Verdict } from '@/lib/render-revision'
import { TakeComparison } from './TakeComparison'
import { RevisionReceipt } from './RevisionReceipt'

interface Props {
  projectId: string
  originalUrl: string
  trial: Trial
  latest: boolean
  onBusy: (busy: boolean) => void
  onReviewed: (result: Reviewed) => void
}

const verdictNames = { shifted: 'Shifted', missing: 'Missing', unsure: 'Unsure', preserved: 'Preserved' }
const answers = { yes: 'Yes', no: 'No', unsure: 'Unsure' }

function Responses<T extends string>({ label, names, value, select }: {
  label: string
  names: Record<T, string>
  value?: T
  select: (answer: T) => void
}) {
  return (
    <div role="group" aria-label={label} className="flex flex-wrap gap-1">
      {(Object.keys(names) as T[]).map(key => (
        <Button key={key} type="button" size="sm" variant={value === key ? 'default' : 'outline'}
          aria-pressed={value === key} onClick={() => select(key)}>{names[key]}</Button>
      ))}
    </div>
  )
}

function Discovery({ projectId, trial, playhead, onBusy }: Pick<Props, 'projectId' | 'trial' | 'onBusy'> & {
  playhead: () => number
}) {
  const cut = trial.review?.cut_version
  const { slot } = trial.candidate.plan
  const [initial, edit] = useState<ChoiceInput>()
  const save = useSaveDirection(projectId)
  if (!cut) return null
  function mark(version: number) {
    const start = Math.min(Math.max(playhead(), slot.start), Math.max(slot.start, slot.end - 0.1))
    edit({
      strength: 'cherished', subject: '', intent: '', reason: '', alternatives: [],
      moment: { cut_version: version, start, end: Math.min(slot.end, start + 1) },
      source_turn: 'Discovered in ' + trial.candidate.id,
    })
  }
  return (
    <div className="space-y-3 rounded-lg bg-primary/5 p-3">
      <p>Clip {slot.index + 1} was accepted in cut {cut}. The original is still available.</p>
      <div className="flex flex-wrap gap-2">
        <Button size="sm" asChild>
          <Link to={'/' + projectId + '/artifacts/final_output/project/' + cut}>Open cut {cut}</Link>
        </Button>
        {!initial && <Button size="sm" variant="outline" onClick={() => mark(cut)}>
          <BookmarkPlus /> Keep a discovery
        </Button>}
      </div>
      {initial && <MomentEditor initial={initial} captureEnd={slot.end} cutVersion={cut} cancel={() => edit(undefined)}
        busy={save.isPending} submit={choice => {
          onBusy(true)
          save.mutate({ create: choice }, {
            onSuccess: () => { edit(undefined); toast.success('Saved in the director’s notebook') },
            onError: error => toast.error(error.message),
            onSettled: () => onBusy(false),
          })
        }} />}
    </div>
  )
}

export function ReviewTrial({ projectId, originalUrl, trial, latest, onReviewed, onBusy }: Props) {
  const viewer = useRef<HTMLDivElement>(null)
  const [expanded, expand] = useState(false)
  useEffect(() => {
    const sync = () => expand(document.fullscreenElement === viewer.current)
    document.addEventListener('fullscreenchange', sync)
    return () => document.removeEventListener('fullscreenchange', sync)
  }, [])
  const { candidate, review } = trial
  const { slot, choices, request } = candidate.plan
  const [improvement, change] = useState<Answer | undefined>(review?.review.improvement)
  const [continuity, match] = useState<Answer | undefined>(review?.review.continuity)
  const [verdicts, set] = useState<Record<string, Verdict>>(review?.review.verdicts ?? {})
  const [focus, select] = useState(choices.find(c => c.resolved)?.resolved)
  const [ready, setReady] = useState(false)
  const head = useRef(slot.start)
  const save = useMutation({
    mutationFn: (body: Review) => revisionApi(projectId, request.cut_version).review(candidate.id, body),
    onMutate: () => onBusy(true),
    onSuccess: result => {
      onReviewed(result)
      toast.success(result.cut_version ? 'Replacement accepted in cut ' + result.cut_version : 'Review saved')
    },
    onSettled: () => onBusy(false),
  })
  const complete = !!improvement && !!continuity && choices.every(choice => verdicts[choice.id])
  const accept = ready && improvement === 'yes' && continuity === 'yes' && choices.every(c => verdicts[c.id] === 'preserved')
  function submit(accept: boolean) {
    if (complete) save.mutate({ improvement, continuity, verdicts, accept })
  }
  return (
    <div ref={viewer} className={expanded ? 'space-y-3 overflow-y-auto bg-card p-5 text-card-foreground' : 'space-y-3'}>
      <div className="flex items-center justify-between gap-2">
        <h4 className="font-semibold">{request.change}</h4>
        {document.fullscreenEnabled && <Button size="sm" variant="outline"
          aria-label={expanded ? 'Exit full screen' : 'Expand comparison'}
          onClick={() => {
            const change = expanded ? document.exitFullscreen() : viewer.current?.requestFullscreen()
            void change?.catch(() => toast.error('Full screen unavailable in this browser.'))
          }}>
          {expanded ? <Minimize2 /> : <Maximize2 />}
        </Button>}
      </div>
      <TakeComparison originalUrl={originalUrl} candidateUrl={getAssetFileUrl(projectId, candidate.media)}
        start={slot.start} end={slot.end} focus={focus ?? undefined} onTime={t => { head.current = t }} onReady={setReady} />
      <Discovery projectId={projectId} trial={trial} playhead={() => head.current} onBusy={onBusy} />
      <fieldset disabled={save.isPending || !!review?.cut_version || !latest} className="min-w-0 space-y-3">
        {choices.map(row => (
          <div className="flex flex-wrap items-center justify-between gap-2 border-t pt-3" key={row.id}>
            <div className="min-w-0 flex-1 basis-48">
              <p className="font-medium">{row.choice.subject} · {row.choice.intent}</p>
              {!verdicts[row.id] && <span className="text-xs text-amber-800 dark:text-amber-300">Needs review</span>}
              {row.resolved && <button type="button" className="ml-1 cursor-pointer text-xs underline"
                onClick={() => select(row.resolved)}>{scope(row.resolved)}</button>}
            </div>
            <Responses label={row.choice.subject} names={verdictNames} value={verdicts[row.id]}
              select={key => set({ ...verdicts, [row.id]: key })} />
          </div>
        ))}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t pt-3">
          Did the change work?
          <Responses label="Improvement" names={answers} value={improvement} select={change} />
        </div>
        <div className="flex flex-wrap items-center justify-between gap-2">
          Does it fit the surrounding footage?
          <Responses label="Continuity" names={answers} value={continuity} select={match} />
        </div>
        {latest && !review?.cut_version && <>
          <p className="text-xs text-muted-foreground">
            {accept ? 'Only this clip will change in a new cut.' :
              'Confirm the change, continuity and every protected detail to accept this clip.'}
          </p>
          <div className="flex flex-wrap gap-2">
            <Button size="sm" variant="outline" disabled={!complete} onClick={() => submit(false)}>Save review</Button>
            <Button size="sm" disabled={!accept} onClick={() => submit(true)}>Accept clip {slot.index + 1}</Button>
          </div>
        </>}
      </fieldset>
      {save.error && <p role="alert" className="text-destructive">{save.error.message}</p>}
      <RevisionReceipt plan={candidate.plan} candidate={candidate} />
    </div>
  )
}
