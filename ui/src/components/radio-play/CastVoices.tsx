import { useState } from 'react'
import { History, Users } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import type { Casting, ReadBook, ReadLine } from '@/lib/casting'

const select = 'h-9 min-w-0 rounded-md border bg-background px-2 text-sm'

function AssignVoice({ speaker, book, casting }: { speaker: string, book: ReadBook, casting: Casting }) {
  const current = book.cast.voices[speaker]
  const [choice, set] = useState(current ?? '')
  const known = book.takes.filter(t => t.line.speaker === speaker && t.source).map(t => t.voice)
  const voices = Array.from(new Set([...book.voices, ...known, ...(current ? [current] : [])]))
  return (
    <div className="flex flex-wrap items-center gap-2 border-b py-2">
      <div className="min-w-0 flex-1 basis-24">
        <p className="text-xs font-semibold uppercase tracking-wider">{speaker}</p>
        <span className="text-xs text-muted-foreground">{current ?? 'Uncast'}</span>
      </div>
      <select aria-label={'Voice for ' + speaker} className={select + ' max-w-40'} value={choice}
        onChange={e => set(e.target.value)}>
        <option value="">Choose voice</option>
        {voices.map(v => <option key={v} value={v}>{v}{book.voices.includes(v) ? '' : ' · Recorded'}</option>)}
      </select>
      <Button size="sm" variant="outline" disabled={!choice || choice === current}
        onClick={() => casting.edit.mutate({ action: 'cast', speaker, voice: choice })}>Cast</Button>
    </div>
  )
}

export function CastVoices({ book, casting }: { book: ReadBook, casting: Casting }) {
  const speakers = [...new Set(book.scenes.flatMap(s => s.lines)
    .filter(l => l.status === 'spoken' && l.speaker).map(l => l.speaker))]
  const [prior, setPrior] = useState('')
  const version = book.cast.version
  return (
    <Dialog>
      <DialogTrigger asChild>
        <Button size="sm" variant="outline"><Users />Cast voices</Button>
      </DialogTrigger>
      <DialogContent className="max-h-[85dvh] overflow-y-auto [overflow-wrap:anywhere]">
        <DialogHeader>
          <DialogTitle>Cast voices</DialogTitle>
          <DialogDescription>
            Set the voice for future readings across scenes. Selected takes stay in place.
            Audition different voices by choosing a line in the script.
          </DialogDescription>
        </DialogHeader>
        <fieldset disabled={casting.busy} className="min-w-0">
          {speakers.map(speaker => (
            <AssignVoice key={speaker + book.cast.voices[speaker]} speaker={speaker} book={book} casting={casting} />
          ))}
          {!speakers.length && <p className="text-sm text-muted-foreground">Confirm the speakers in the script first.</p>}
          {version > 1 && (
            <div className="mt-5 space-y-2">
              <p className="text-sm font-semibold">Restore a previous pairing</p>
              <p className="text-xs text-muted-foreground">
                Restores all voice assignments, chosen takes and line corrections. Current version {version} stays available.
              </p>
              <div className="flex flex-wrap items-center gap-2">
                <select aria-label="Earlier casting version" className={select} value={prior} onChange={e => setPrior(e.target.value)}>
                  <option value="">Choose version</option>
                  {Array.from({ length: version - 1 }, (_, i) => version - 1 - i)
                    .map(v => <option key={v} value={v}>Version {v}</option>)}
                </select>
                <Button variant="outline" size="sm" disabled={!prior} onClick={() =>
                  casting.edit.mutate({ action: 'restore', restore_version: Number(prior) }, { onSuccess: () => setPrior('') })}>
                  <History />Restore cast
                </Button>
              </div>
            </div>
          )}
        </fieldset>
      </DialogContent>
    </Dialog>
  )
}

export function CorrectLine({ line, casting }: { line: ReadLine, casting: Casting }) {
  const [speaker, setSpeaker] = useState(line.speaker)
  const [text, setText] = useState(line.text)
  const [action, setAction] = useState(line.status === 'action')
  const [open, setOpen] = useState(line.status === 'review')
  return (
    <div className="text-sm">
      <Button variant="link" size="sm" className="px-0" aria-expanded={open} onClick={() => setOpen(!open)}>
        {open ? 'Hide correction' : 'Correct line or speaker'}
      </Button>
      {open && <form className="space-y-2 rounded-lg border p-3" onSubmit={e => {
        e.preventDefault()
        casting.edit.mutate({ action: 'correct', line_id: line.id,
          correction: { text: text.trim(), speaker: speaker.trim() || 'Action', action } },
        { onSuccess: () => setOpen(false) })
      }}>
        <p className="text-xs text-muted-foreground">Original · {line.original}</p>
        <label className="flex items-start gap-2">
          <input type="checkbox" className="mt-1" checked={action} onChange={e => setAction(e.target.checked)} />
          Stage direction · leave unspoken
        </label>
        {!action && <label className="block">Speaker
          <Input value={speaker} required maxLength={4000} onChange={e => setSpeaker(e.target.value)} />
        </label>}
        <label className="block">{action ? 'Direction' : 'Words to speak'}
          <Textarea value={text} required maxLength={4000} onChange={e => setText(e.target.value)} />
        </label>
        <p className="text-xs text-muted-foreground">Only the reading changes. The screenplay stays intact.</p>
        <Button size="sm" disabled={!text.trim() || (!action && !speaker.trim())}>Confirm line</Button>
      </form>}
    </div>
  )
}
