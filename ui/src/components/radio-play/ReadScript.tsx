import { AudioLines, Check, Play, Square } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { selectedTake, type ReadBook, type ReadLine, type ReadScene, type Take } from '@/lib/casting'
import { cn } from '@/lib/utils'
import type { Auditions } from './useAuditions'

interface Props {
  book: ReadBook
  scene: ReadScene
  line?: ReadLine
  player: Auditions
  choose: (sceneId: string, lineId?: string) => void
  busy: boolean
}

export function ReadScript({ book, scene, line, player, choose, busy }: Props) {
  const candidates = scene.lines.filter(item => item.status !== 'action')
  const speakers = [...new Set(candidates.map(item => item.speaker))]
  const chosen = candidates.map(l => selectedTake(book, l)).filter((take): take is Take => !!take)
  const review = candidates.filter(l => l.status === 'review').length
  return (
    <div className="min-w-0 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="text-xs text-muted-foreground">
          {chosen.length} of {candidates.length} selected{review > 0 && ' · ' + review + ' to review'}
        </p>
        {!!chosen.length && <Button variant="outline" size="sm" onClick={() => player.play('scene', chosen)}>
          {player.playing === 'scene' ? <><Square />Stop</> : <><Play />Play selected lines</>}
        </Button>}
      </div>
      <div className="max-h-[36dvh] space-y-1 overflow-y-auto px-0.5 py-1 @2xl:max-h-[66dvh]">
        {!scene.lines.length && <p className="py-4 text-sm text-muted-foreground">No spoken lines in this scene.</p>}
        {scene.lines.map(item => {
          const current = item.id === line?.id
          const take = selectedTake(book, item)
          const audible = player.active && book.takes.some(t => t.id === player.active && t.line.id === item.id)
          return (
            <button type="button" key={item.id} aria-pressed={current} disabled={busy}
              ref={node => {
                if (node && (audible || (current && !player.active))) {
                  const parent = node.parentElement
                  if (!parent) return
                  const delta = node.getBoundingClientRect().top - parent.getBoundingClientRect().top
                  if (delta < 0 || delta + node.offsetHeight > parent.clientHeight) {
                    parent.scrollTop += delta - parent.clientHeight / 3
                  }
                }
              }}
              className={cn('block w-full cursor-pointer rounded-lg border-l-[3px] p-3 text-left [overflow-wrap:anywhere] hover:bg-muted',
                current ? 'border-primary bg-primary/10' : 'border-transparent', audible && 'bg-primary/15')}
              onClick={() => { player.stop(); choose(scene.id, item.id) }}>
              <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
                <span className={cn('text-[11px] font-semibold uppercase tracking-wider',
                  speakers.indexOf(item.speaker) % 2 === 0 ? 'text-primary' : 'text-violet-700 dark:text-violet-300')}>
                  {item.status === 'action' ? 'Stage direction' : item.speaker || 'Unknown speaker'}
                </span>
                {audible && <AudioLines className="size-4 text-primary" />}
                {item.status === 'review' && <span className="text-xs text-amber-800 dark:text-amber-300">Check line</span>}
                {book.stale.includes(item.id) && <span className="text-xs text-destructive">Check take</span>}
                {take && <span className="ml-auto inline-flex items-center gap-1 text-xs text-primary">
                  <Check className="size-3" />{take.voice}{take.temporary && ' · Temp'}
                </span>}
              </span>
              {item.hint && <span className="block text-xs text-muted-foreground">{item.hint}</span>}
              <span className={cn('block font-serif text-lg leading-snug', item.status === 'action' && 'italic text-muted-foreground')}>
                {item.text}
              </span>
            </button>
          )
        })}
      </div>
    </div>
  )
}
