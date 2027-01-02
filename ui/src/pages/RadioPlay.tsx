import { AudioLines, Loader2, Square } from 'lucide-react'
import { useParams, useSearchParams } from 'react-router-dom'
import { AuditionForm } from '@/components/radio-play/AuditionForm'
import { CastVoices, CorrectLine } from '@/components/radio-play/CastVoices'
import { ReadScript } from '@/components/radio-play/ReadScript'
import { TakeList } from '@/components/radio-play/TakeList'
import { useAuditions } from '@/components/radio-play/useAuditions'
import { Button } from '@/components/ui/button'
import { useCasting, type Casting, type ReadBook } from '@/lib/casting'

function Studio({ book, casting, projectId }: { book: ReadBook, casting: Casting, projectId: string }) {
  const [query, navigate] = useSearchParams()
  const player = useAuditions(projectId)
  const scene = book.scenes.find(s => s.id === query.get('scene'))
    ?? book.scenes.find(s => s.lines.some(l => l.status === 'spoken')) ?? book.scenes[0]
  const line = scene?.lines.find(l => l.id === query.get('line')) ?? scene?.lines.find(l => l.status === 'spoken') ?? scene?.lines[0]
  function choose(sceneId: string, lineId?: string) {
    player.stop()
    navigate(lineId ? { scene: sceneId, line: lineId } : { scene: sceneId }, { replace: true })
  }
  if (!scene) return <p>Break down your screenplay into scenes to start casting.</p>
  return (
    <main className="@container mx-auto w-full min-w-0 max-w-6xl space-y-4 text-sm [overflow-wrap:anywhere]">
      <div className="rounded-xl border bg-card p-4 text-card-foreground sm:p-5">
        <header className="flex flex-wrap items-center gap-3 border-b pb-4">
          <h1 className="flex items-center gap-2 text-lg font-semibold"><AudioLines className="size-5 text-primary" />Radio play</h1>
          <select className="h-9 min-w-0 flex-1 basis-44 truncate rounded-md border bg-background px-2"
            disabled={casting.busy} aria-label="Scene" value={scene.id} onChange={e => choose(e.target.value)}>
            {book.scenes.map((s, i) => <option key={s.id} value={s.id}>{i + 1} · {s.heading}</option>)}
          </select>
          <CastVoices book={book} casting={casting} />
          {player.playing && <Button size="sm" variant="secondary" onClick={player.stop}><Square />Stop playback</Button>}
        </header>
        <div className="grid min-w-0 gap-4 pt-4 @2xl:grid-cols-[minmax(0,1.4fr)_minmax(18rem,1fr)]">
          <ReadScript {...{ book, scene, line, player, choose, busy: casting.busy }} />
          {line && <aside className="min-w-0 border-t pt-4 @2xl:border-t-0 @2xl:border-l @2xl:pt-0 @2xl:pl-4">
            <fieldset key={JSON.stringify([line.id, line.speaker, line.text, line.status, book.cast.voices[line.speaker]])}
              disabled={casting.busy} className="min-w-0 space-y-3">
              <div>
                <h2 className="font-semibold">{line.status === 'spoken' ? 'Direct ' + line.speaker : 'Check this line'}</h2>
                {line.status === 'spoken' && <p className="text-xs text-muted-foreground">
                  {book.cast.voices[line.speaker] ? 'Cast voice · ' + book.cast.voices[line.speaker] : 'No voice cast yet'}
                </p>}
                <CorrectLine {...{ line, casting }} />
              </div>
              {line.status === 'spoken' && <>
                <AuditionForm {...{ projectId, scene, line, book, casting, stop: player.stop }} />
                <TakeList {...{ book, line, scene, player, casting }} />
              </>}
            </fieldset>
          </aside>}
        </div>
      </div>
    </main>
  )
}

export default function RadioPlay() {
  const { projectId = '' } = useParams()
  const casting = useCasting(projectId)
  if (!casting.book.data) {
    return casting.book.error
      ? <div role="alert">{casting.book.error.message} <Button variant="outline" onClick={() => void casting.book.refetch()}>Retry</Button></div>
      : <p className="flex items-center gap-2"><Loader2 className="size-4 animate-spin" />Loading the read…</p>
  }
  return <Studio key={projectId} book={casting.book.data} casting={casting} projectId={projectId} />
}
