import { Check, Play, Square } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { matches, selectedTake, type Casting, type ReadBook, type ReadLine, type ReadScene, type Take } from '@/lib/casting'
import { ListeningNotes } from './ListeningNotes'
import { exchange, type Auditions } from './useAuditions'

interface Props {
  book: ReadBook
  line: ReadLine
  scene: ReadScene
  player: Auditions
  casting: Casting
}

function TakeRow({ book, line, scene, player, casting, take }: Props & { take: Take }) {
  const current = selectedTake(book, line)?.id === take.id
  const valid = matches(take, line) && !(book.stale.includes(line.id) && book.cast.selected[line.id] === take.id)
  const context = exchange(book, scene, line, take)
  const pair = 'pair-' + take.id
  const assigned = book.cast.voices[line.speaker]
  return (
    <div className="space-y-2 border-t py-3 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <Button size="icon-sm" variant="outline" aria-label={(player.playing === take.id ? 'Stop ' : 'Play ') + take.voice}
          onClick={() => player.play(take.id, [take])}>
          {player.playing === take.id ? <Square /> : <Play />}
        </Button>
        <div className="min-w-0 flex-1 basis-24">
          <p className="font-medium">{take.voice} · {take.duration.toFixed(1)} s</p>
          <p className="text-xs text-muted-foreground">{take.direction || 'No direction'}</p>
        </div>
        {current && <span className="flex items-center gap-1 text-xs text-primary"><Check />Selected</span>}
      </div>
      {current && assigned && assigned !== take.voice && (
        <p className="text-xs text-amber-800 dark:text-amber-300">Selected voice differs from the cast voice, {assigned}.</p>
      )}
      {take.temporary && <p className="text-xs text-amber-800 dark:text-amber-300">Temporary</p>}
      {take.review && <ListeningNotes review={take.review} />}
      {valid ? <div className="flex flex-wrap gap-1">
        {context.length > 1 && (
          <Button size="sm" variant="outline" onClick={() => player.play(pair, context)}>
            {player.playing === pair ? <><Square />Stop</> : <><Play />In context</>}
          </Button>
        )}
        {!current && <Button size="sm" variant="secondary" onClick={() => {
          player.stop()
          casting.edit.mutate({ action: 'select', line_id: line.id, take_id: take.id })
        }}>Use take</Button>}
        {assigned !== take.voice && <Button size="sm" variant="ghost" onClick={() =>
          casting.edit.mutate({ action: 'cast', speaker: line.speaker, voice: take.voice })}>
          Cast voice
        </Button>}
      </div> : <p className="text-xs text-muted-foreground">Earlier or unavailable performance · {take.line.text}</p>}
      <details className="text-xs text-muted-foreground">
        <summary className="cursor-pointer">Source · {take.id.slice(-6)}</summary>
        <p>{take.rights}</p>
        <p>{take.model} · {take.review && 'Total including checks · '}{take.cost_usd === null ? 'Cost unknown' : '$' + take.cost_usd.toFixed(5)}</p>
        {take.request_id && <p>Request {take.request_id}</p>}
        {take.review?.receipts.map((r, index) => <p key={r.request_id}>
          {index === 0 ? 'Transcript' : 'Review'} · {r.model} · ${r.cost_usd.toFixed(5)} · {r.request_id}
        </p>)}
        {take.source && <p>{take.source.entity_id} · v{take.source.version}</p>}
        {take.prompt && <p className="whitespace-pre-wrap">{take.prompt}</p>}
      </details>
    </div>
  )
}

export function TakeList(props: Props) {
  const { book, line, casting, player } = props
  const takes = book.takes.filter(t => t.line.id === line.id)
  if (!takes.length) return null
  return (
    <div className="space-y-1">
      <div className="flex flex-wrap items-center justify-between gap-1">
        <h3 className="font-semibold">Takes · {takes.length}</h3>
        {book.cast.selected[line.id] && <Button variant="ghost" size="sm" onClick={() => {
          player.stop()
          casting.edit.mutate({ action: 'clear', line_id: line.id })
        }}>Clear selection</Button>}
      </div>
      <p className="text-xs text-muted-foreground">In context plays up to two selected lines on either side. Unfilled lines are skipped. Other voices stay fixed.</p>
      {takes.map(take => <TakeRow key={take.id} {...props} take={take} />)}
    </div>
  )
}
