import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import type { Moment } from '@/lib/directorial-intent'
import type { Note } from '@/lib/screening'

interface Props {
  note: Note
  captureEnd: number
  preview: (moment: Moment, skip: boolean) => void
  cancel: () => void
  update: (note: Note) => void
}

export function NoteEditor({ note, captureEnd, preview, cancel, update }: Props) {
  const [text, setText] = useState(note.text)
  const [range, setRange] = useState(note.moment)
  const valid = Number.isFinite(range.start) && Number.isFinite(range.end)
    && range.start >= 0 && range.end > range.start && range.end <= captureEnd

  function nudge(delta: number) {
    const length = range.end - range.start
    const start = Math.min(captureEnd - length, Math.max(0, range.start + delta))
    setRange({ ...range, start, end: Math.min(start + length, captureEnd) })
  }

  return (
    <form className="space-y-2" onSubmit={e => {
      e.preventDefault()
      if (valid && text.trim()) {
        update({ ...note, text: text.trim(), moment: range, needsTime: false })
      }
    }}>
      <label className="block">Comment
        <Textarea required maxLength={4000} value={text} onChange={e => setText(e.target.value)} />
      </label>
      <div className="grid grid-cols-2 gap-2">
        {(['start', 'end'] as const).map(field => (
          <label key={field}>{field === 'start' ? 'Start' : 'End'} (seconds)
            <Input type="number" min={0} max={Number.isFinite(captureEnd) ? captureEnd : undefined}
              step="any" required value={Number.isFinite(range[field]) ? range[field] : ''}
              onChange={e => setRange({ ...range, [field]: e.target.valueAsNumber })} />
          </label>
        ))}
      </div>
      {!valid && <p role="alert">Choose a range inside this cut with an end after the start.</p>}
      <div className="flex flex-wrap gap-1">
        <Button type="button" variant="outline" size="sm" disabled={!valid || range.start === 0}
          onClick={() => nudge(-2)}>2s earlier</Button>
        <Button type="button" variant="outline" size="sm" disabled={!valid || range.end >= captureEnd}
          onClick={() => nudge(2)}>2s later</Button>
        <Button type="button" variant="ghost" size="sm" disabled={!valid}
          onClick={() => preview(range, false)}>Replay range</Button>
        <Button type="button" variant="ghost" size="sm" disabled={!valid}
          onClick={() => preview(range, true)}>Preview skip</Button>
      </div>
      <p className="text-xs text-muted-foreground">
        Changes affect this draft. Saved transcripts and notebook choices keep their original contents.
      </p>
      <div className="flex flex-wrap justify-end gap-2">
        <Button type="button" variant="ghost" size="sm" onClick={cancel}>Cancel</Button>
        <Button size="sm" disabled={!valid || !text.trim()}>
          {note.needsTime ? 'Confirm timing' : 'Update note'}
        </Button>
      </div>
    </form>
  )
}
