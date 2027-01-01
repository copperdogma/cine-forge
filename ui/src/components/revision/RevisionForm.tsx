import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { LockKeyhole } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { importance, scope, timecode } from '@/lib/directorial-intent'
import { revisionApi, type Candidate, type RevisionContext, type RevisionPlan, type RevisionRequest } from '@/lib/render-revision'
import { RevisionReceipt } from './RevisionReceipt'

interface Props {
  projectId: string
  cutVersion: number
  context: RevisionContext
  startTime: number
  onCreated: (candidate: Candidate) => void
  onBusy: (busy: boolean) => void
}

const select = 'mt-1 block h-9 w-full min-w-0 rounded-md border border-input bg-background px-2'
const risks = 'text-xs text-muted-foreground'

function Settings({ input, context, update }: {
  input: RevisionRequest
  context: RevisionContext
  update: (value: RevisionRequest) => void
}) {
  return (
    <div className="space-y-3">
      <div className="grid gap-3 @lg:grid-cols-2">
        <label className="min-w-0">Clip to replace
          <select className={select} value={input.slot} onChange={e => update({
            ...input, slot: Number(e.target.value), exact: [], compatible: [],
          })}>
            {context.slots.map(s => (
              <option key={s.index} value={s.index}>
                {s.index + 1} · {s.scene} · {timecode(s.start)}–{timecode(s.end)}
              </option>
            ))}
          </select>
        </label>
        <label className="min-w-0">How to try it
          <select className={select} value={input.target} onChange={e => update({
            ...input, target: e.target.value as RevisionRequest['target'],
            pack: e.target.value === 'crop' ? null : input.pack ?? context.packs[0],
          })}>
            <option value="crop">Reframe locally · Free</option>
            <option value="references" disabled={!context.packs.length}>Render with references</option>
            <option value="text" disabled={!context.packs.length}>Render with text only</option>
          </select>
        </label>
      </div>
      {input.target === 'crop' ? (
        <>
          <div className="grid gap-3 @lg:grid-cols-2">
            <label>Zoom · {input.zoom.toFixed(2)}×
              <input className="block w-full" type="range" min="1.01" max="2" step="0.01" value={input.zoom}
                onChange={e => update({ ...input, zoom: Number(e.target.value) })} />
            </label>
            <label>Horizontal position · {Math.round(input.center * 100)}%
              <input className="block w-full" type="range" min="0" max="1" step="0.01" value={input.center}
                onChange={e => update({ ...input, center: Number(e.target.value) })} />
            </label>
          </div>
          <p className={risks}>Only the sliders change the picture. Describe your goal below to judge the result.</p>
        </>
      ) : <label className="block">Renderer
        <select className={select} value={input.pack ?? ''} onChange={e => update({ ...input, pack: e.target.value })}>
          {context.packs.map(pack => <option key={pack}>{pack}</option>)}
        </select>
      </label>}
      <label className="block">What should change?
        <Textarea className="mt-1" rows={2} maxLength={4000} placeholder="Move closer to Rose."
          value={input.change} onChange={e => update({ ...input, change: e.target.value })} />
      </label>
    </div>
  )
}

function Protections({ plan, recheck }: {
  plan: RevisionPlan
  recheck: (input: RevisionRequest) => void
}) {
  function toggle(field: 'compatible' | 'exact', id: string) {
    const ids = plan.request[field]
    recheck({ ...plan.request, [field]: ids.includes(id) ? ids.filter(v => v !== id) : [...ids, id] })
  }
  return (
    <div className="space-y-2">
      <h4 className="font-medium">What to preserve</h4>
      {!plan.choices.length && <p className={risks}>There are no active choices for this clip.</p>}
      {plan.choices.map(row => (
        <div key={row.id} className="space-y-2 rounded-lg border p-3">
          <div className="flex flex-wrap items-center gap-1">
            {row.locked && <LockKeyhole className="size-3" aria-label="Locked" />}
            <b>{row.choice.subject}</b> · {importance[row.choice.strength]}
          </div>
          <p>{row.choice.intent}</p>
          <p className={risks}>{row.choice.reason} · {row.status === 'unresolved' ? 'Check original timing' : scope(row.resolved)}</p>
          <label className="flex items-start gap-2">
            <input className="mt-1" type="checkbox" checked={plan.request.exact.includes(row.id)}
              onChange={() => toggle('exact', row.id)} />
            Keep exact footage (blocks replacement)
          </label>
          {row.locked && plan.choices.some(c => row.overlaps.includes(c.id)) && (
            <label className="flex items-start gap-2">
              <input className="mt-1" type="checkbox" checked={plan.request.compatible.includes(row.id)}
                onChange={() => toggle('compatible', row.id)} />
              This lock is compatible with the overlapping choices.
            </label>
          )}
        </div>
      ))}
      {plan.choices.length > 0 && <p className={risks}>
        Each choice needs your review. Resolve incompatible choices in the notebook before continuing.
      </p>}
    </div>
  )
}

export function RevisionForm({ projectId, cutVersion, context, startTime, onCreated, onBusy }: Props) {
  const api = revisionApi(projectId, cutVersion)
  const [input, update] = useState<RevisionRequest>(() => ({
    cut_version: cutVersion, slot: context.slots.find(s => s.start <= startTime && startTime < s.end)?.index
      ?? context.slots.at(-1)?.index ?? 0, target: 'crop', change: '', zoom: 1.25, center: 0.5,
    pack: null, compatible: [], exact: [],
  }))
  const [plan, setPlan] = useState<RevisionPlan>()
  const [allow, setAllow] = useState(false)
  const check = useMutation({ mutationFn: api.plan, onSuccess: setPlan })
  const create = useMutation({
    mutationFn: (value: RevisionPlan) => api.generate(value, allow),
    onMutate: () => onBusy(true),
    onSuccess: onCreated,
    onSettled: () => onBusy(false),
  })
  function recheck(request: RevisionRequest) {
    setAllow(false)
    create.reset()
    check.mutate(request)
  }
  const paid = input.target !== 'crop'
  const error = check.error ?? create.error
  return (
    <fieldset className="min-w-0 space-y-3" disabled={check.isPending || create.isPending}>
      {!plan ? <>
        <Settings input={input} update={update} context={context} />
        <Button size="sm" disabled={!input.change.trim()} onClick={() => recheck(input)}>
          {check.isPending ? 'Checking…' : 'Check plan'}
        </Button>
      </> : <>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="font-medium">{plan.request.change}</p>
          <Button variant="outline" size="sm" onClick={() => {
            update(plan.request)
            setPlan(undefined)
            check.reset()
            create.reset()
          }}>Edit plan</Button>
        </div>
        <Protections plan={plan} recheck={recheck} />
        <RevisionReceipt plan={plan} />
        {paid && <label className="flex items-start gap-2">
          <input type="checkbox" className="mt-1" checked={allow} onChange={e => setAllow(e.target.checked)} />
          I agree to send the listed inputs and instructions to {plan.delivery.renderer} for one paid render.
        </label>}
        <Button size="sm" disabled={!!plan.delivery.blockers.length || !!check.error || (paid && !allow)}
          onClick={() => create.mutate(plan)}>
          {create.isPending ? 'Creating candidate…' : paid ? 'Start paid render' : 'Create candidate'}
        </Button>
      </>}
      {error && <p role="alert" className="text-destructive">{error.message}</p>}
    </fieldset>
  )
}
