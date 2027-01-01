import { useState, type RefObject } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { importance, scope, type ChoiceInput, type Moment } from '@/lib/directorial-intent'

interface EditorProps {
  initial: ChoiceInput
  videoRef?: RefObject<HTMLVideoElement | null>
  captureEnd: number
  cutVersion?: number
  busy: boolean
  submit: (value: ChoiceInput) => void
  cancel: () => void
}

function RangeFields({ moment, change, videoRef, cutVersion, captureEnd }: Pick<EditorProps, 'videoRef' | 'cutVersion' | 'captureEnd'> & {
  moment: Moment
  change: (value: Moment) => void
}) {
  function mark(field: 'start' | 'end') {
    const video = videoRef?.current
    if (!video) return
    video.pause()
    change({ ...moment, [field]: Math.min(video.currentTime, captureEnd) })
  }
  return (
    <fieldset className="space-y-2 rounded-lg bg-sky-500/5 p-3">
      <div className="text-xs font-medium text-sky-700 dark:text-sky-300">
        {moment.end > moment.start ? scope(moment) : 'Choose an end after the start'}
      </div>
      <div className="grid gap-3 sm:grid-cols-2">
        {(['start', 'end'] as const).map((field, i) => (
          <div key={field} className="flex items-end gap-1">
            <label className="min-w-0 flex-1">
              {i ? 'End' : 'Start'} (seconds)
              <Input type="number" required step="any" min="0"
                max={cutVersion === moment.cut_version && Number.isFinite(captureEnd) ? captureEnd : undefined}
                value={Number.isFinite(moment[field]) ? moment[field] : ''}
                onChange={e => change({ ...moment, [field]: e.target.valueAsNumber })} />
            </label>
            {videoRef && cutVersion === moment.cut_version && (
              <Button variant="outline" type="button" onClick={() => mark(field)}>
                {i ? 'Set out' : 'Set in'}
              </Button>
            )}
          </div>
        ))}
      </div>
      {videoRef && cutVersion === moment.cut_version && (
        <p className="text-xs text-muted-foreground">Scrub the player, then set each point at the playhead.</p>
      )}
    </fieldset>
  )
}

export function MomentEditor({ initial, videoRef, cutVersion, captureEnd, busy, submit, cancel }: EditorProps) {
  const [value, set] = useState(initial)
  const [alternatives, setAlternatives] = useState(initial.alternatives.join('\n'))
  const canSave = value.subject.trim() && value.intent.trim() && value.reason.trim()
    && (!value.moment || value.moment.end > value.moment.start)
  return (
    <form className="space-y-3 text-sm" onSubmit={e => {
      e.preventDefault()
      if (busy || !canSave) return
      submit({ ...value, alternatives: alternatives.split('\n').map(s => s.trim()).filter(Boolean) })
    }}>
      {value.moment && <RangeFields captureEnd={captureEnd} moment={value.moment} videoRef={videoRef} cutVersion={cutVersion}
        change={moment => set({ ...value, moment })} />}
      <div className="grid gap-3 sm:grid-cols-2">
        <label>Subject
          <Input required maxLength={4000} placeholder="Rose" value={value.subject}
            onChange={e => set({ ...value, subject: e.target.value })} />
        </label>
        <label>Importance
          <select className="block h-9 w-full rounded-md border border-input bg-background px-2"
            value={value.strength}
            onChange={e => set({ ...value, strength: e.target.value as ChoiceInput['strength'] })}>
            {Object.entries(importance).map(([k, label]) => <option key={k} value={k}>{label}</option>)}
          </select>
        </label>
      </div>
      <label className="block">What matters here?
        <Textarea required maxLength={4000} value={value.intent} placeholder="Keep her glance. The pause can go."
          onChange={e => set({ ...value, intent: e.target.value })} />
      </label>
      <label className="block">Why?
        <Input required maxLength={4000} value={value.reason} placeholder="She’s irritated but still fond of him."
          onChange={e => set({ ...value, reason: e.target.value })} />
      </label>
      <details>
        <summary className="cursor-pointer text-muted-foreground">Alternatives and source</summary>
        <label className="mt-2 block">Alternatives considered (one per line)
          <Textarea value={alternatives} onChange={e => setAlternatives(e.target.value)} />
        </label>
        <label className="mt-2 block">Original comment
          <Input maxLength={4000} value={value.source_turn ?? ''}
            onChange={e => set({ ...value, source_turn: e.target.value.trim() ? e.target.value : null })} />
        </label>
      </details>
      <div className="flex justify-end gap-2">
        <Button type="button" variant="ghost" disabled={busy} onClick={cancel}>Cancel</Button>
        <Button disabled={!canSave || busy}>{busy ? 'Saving…' : 'Save choice'}</Button>
      </div>
    </form>
  )
}
