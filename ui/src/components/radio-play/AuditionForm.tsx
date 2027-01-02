import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Plus } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { getAssetFileUrl, injectAsset } from '@/lib/api/assets'
import { selectedTake, type Casting, type ReadBook, type ReadLine, type ReadScene } from '@/lib/casting'

interface Props {
  projectId: string
  book: ReadBook
  scene: ReadScene
  line: ReadLine
  casting: Casting
  stop: () => void
}

const select = 'mt-1 block h-9 w-full min-w-0 rounded-md border bg-background px-2 text-sm'
const detail = 'text-xs leading-relaxed text-muted-foreground'

function Recordings({ projectId, scene, book, casting, id, setId }: Props & {
  id: string
  setId: (id: string) => void
}) {
  const recording = book.recordings.find(r => r.id === id)
  const upload = useMutation({
    mutationFn: (file: File) => injectAsset(projectId, {
      target_kind: 'scene', target_id: scene.id, purpose: 'Recorded dialogue', file,
    }),
    onSuccess: async result => {
      const added = [...result.assets].reverse().find(a => !book.recordings.some(r => r.id === a.asset_id) && a.asset_type === 'audio')
      await casting.book.refetch()
      if (added) setId(added.asset_id)
    },
  })
  return (
    <>
      <label className="block">Project recording
        <select className={select} value={id} disabled={upload.isPending} onChange={e => setId(e.target.value)}>
          <option value="">Choose a recording</option>
          {book.recordings.map(r => <option key={r.id} value={r.id}>{r.label}</option>)}
        </select>
      </label>
      {recording && <audio data-audition-preview className="h-9 w-full" controls preload="none" src={getAssetFileUrl(projectId, recording.media)} />}
      <label className="block">Add a recording to this scene
        <Input type="file" accept="audio/*" disabled={upload.isPending} onChange={e => {
          const file = e.target.files?.[0]
          if (file) upload.mutate(file)
          e.target.value = ''
        }} />
      </label>
      <p className={detail}>
        {upload.isPending ? 'Adding audio…' : 'Choosing a file stores it in this project. Use one line, up to 5 min and 64 MiB. Recordings stay local and skip Google review.'}
      </p>
      {upload.error && <p role="alert" className="text-destructive">{upload.error.message}</p>}
    </>
  )
}

export function AuditionForm(props: Props) {
  const { book, line, casting, stop } = props
  const current = book.cast.voices[line.speaker]
  const [local, setLocal] = useState(!!current && !book.voices.includes(current))
  const [id, setId] = useState('')
  const [voice, setVoice] = useState(book.voices.includes(current) ? current : '')
  const [name, setName] = useState(book.voices.includes(current) ? '' : current ?? '')
  const [rights, setRights] = useState('')
  const [direction, setDirection] = useState(line.hint.slice(0, 1000))
  const [temporary, setTemporary] = useState(false)
  const [grantedVersion, setGrantedVersion] = useState<number>()
  const [retry, setRetry] = useState(false)
  const allow = grantedVersion === book.cast.version
  function consent(checked: boolean) {
    setGrantedVersion(checked ? book.cast.version : undefined)
    setRetry(false)
  }
  const selected = selectedTake(book, line)
  const reference = selected?.voice === voice && !selected.source ? selected : undefined
  const stockName = book.voices.some(v => v.toLowerCase() === name.trim().toLowerCase())
  const enabled = local
    ? !!(!stockName && name.trim() && rights.trim() && book.recordings.some(r => r.id === id))
    : !!voice && allow && book.configured
  function submit() {
    if (!enabled || casting.busy) return
    stop()
    casting.audition.mutate({
      line_id: line.id, voice: local ? name.trim() : voice, direction, temporary,
      recording_id: local ? id : undefined, rights: local ? rights.trim() : undefined,
      allow_provider: !local && allow,
      allow_retry: !local && allow && retry,
    })
    consent(false)
  }
  return (
    <div className="min-w-0 space-y-2.5 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <label className="min-w-0 flex-1 basis-32">Voice
          <select className={select} value={local ? '_local' : voice} onChange={e => {
            const value = e.target.value
            setLocal(value === '_local')
            if (value !== '_local') setVoice(value)
            consent(false)
          }}>
            <option value="">Choose voice</option>
            <option value="_local">Use a recording</option>
            {book.voices.map(v => <option key={v} value={v}>{v}{v === current ? ' · Cast' : ''}</option>)}
          </select>
        </label>
        {!local && voice && current !== voice && <Button size="sm" variant="outline" className="mt-5" onClick={() =>
          casting.edit.mutate({ action: 'cast', speaker: line.speaker, voice })}>Cast {voice}</Button>}
      </div>
      {local && <>
        <Recordings {...props} id={id} setId={setId} />
        <label className="block">Voice label<Input maxLength={120} value={name} onChange={e => setName(e.target.value)} /></label>
        {stockName && <p role="alert" className="text-destructive">A stock voice uses this name. Choose a distinct recording label.</p>}
        <label className="block">Permission to use this performance
          <Input placeholder="Source and allowed use" maxLength={500} value={rights} onChange={e => setRights(e.target.value)} />
        </label>
      </>}
      <label className="block">{local ? 'Performance notes' : 'Direction'}
        <Textarea value={direction} placeholder="A little irritated, just under the surface." maxLength={1000}
          onChange={e => { setDirection(e.target.value); consent(false) }} />
      </label>
      <label className="flex items-start gap-2 text-xs">
        <input type="checkbox" checked={temporary} onChange={e => setTemporary(e.target.checked)} />Temporary performance
      </label>
      {!local && (
        <div className="space-y-2 rounded-lg bg-muted/60 p-2.5">
          <p className="font-serif text-base">“{line.text}”</p>
          <p className={detail}>
            Google · {book.model} · AI voice. Free-tier content may be used for product improvement.
          </p>
          {book.configured ? <>
            <label className="flex items-start gap-2 text-xs leading-relaxed">
              <input className="mt-0.5" type="checkbox" checked={allow} disabled={!voice} onChange={e => consent(e.target.checked)} />
              <span>Send this line, voice and direction to Google for one paid take. Allow two paid Neon checks
                {' '}on the generated audio for transcription and performance.
                {reference && <> Include the selected {voice} take ({reference.id.slice(-6)}) for comparison.</>}
              </span>
            </label>
            <label className="flex items-start gap-2 text-xs leading-relaxed">
              <input className="mt-0.5" type="checkbox" checked={allow && retry} disabled={!allow}
                onChange={e => setRetry(e.target.checked)} />
              Allow one extra paid take and checks if the words, audio or acting miss the brief.
            </label>
            <p aria-live="polite" className={detail}>
              <strong className="text-foreground">Estimated maximum {allow && retry ? '$1.26 for two attempts' : '$0.63 per attempt'}</strong>
              {' '}including checks. Actual charges may vary.
            </p>
          </> : <p className={detail}>Configure Gemini access on the server, or use a recording.</p>}
        </div>
      )}
      <Button size="sm" disabled={!enabled || casting.busy} onClick={submit}>
        <Plus />{casting.audition.isPending ? local ? 'Adding take…' : 'Generating and checking…' : local ? 'Add as take' : 'Try another read'}
      </Button>
    </div>
  )
}
