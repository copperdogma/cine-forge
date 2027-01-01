import { useRef, useState } from 'react'
import { History, LockKeyhole, Play } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogDescription, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
import { getAssetFileUrl } from '@/lib/api'
import { importance, scope, useChoiceHistory, type Change, type ChoiceView } from '@/lib/directorial-intent'

interface Props {
  projectId: string
  row: ChoiceView
  all: ChoiceView[]
  busy: boolean
  edit: () => void
  save: (change: Change) => void
  pause: () => void
  jump?: (start: number) => void
}

function Replay({ projectId, row, pause }: Pick<Props, 'projectId' | 'pause' | 'row'>) {
  const { moment } = row.choice
  const frame = useRef(0)
  const [failed, setFailed] = useState(false)
  if (!moment || !row.media) return null
  const url = getAssetFileUrl(projectId, row.media)
  const end = moment.end
  function stopAtEnd(video: HTMLVideoElement) {
    if (!video.isConnected || video.paused) return
    if (video.currentTime >= end) {
      video.pause()
      video.currentTime = end
      return
    }
    frame.current = requestAnimationFrame(() => stopAtEnd(video))
  }
  return (
    <Dialog onOpenChange={open => { if (open) pause() }}>
      <DialogTrigger asChild>
        <Button size="sm" variant="outline"><Play /> Replay original</Button>
      </DialogTrigger>
      <DialogContent className="max-h-[90dvh] overflow-y-auto sm:max-w-3xl">
        <DialogTitle className="break-words pr-6">{row.choice.subject}</DialogTitle>
        <DialogDescription>{scope(moment)}</DialogDescription>
        <video controls playsInline autoPlay className="w-full rounded-lg bg-black"
          src={url + '#t=' + moment.start}
          onError={() => setFailed(true)}
          onPause={event => {
            cancelAnimationFrame(frame.current)
            if (event.currentTarget.currentTime > end) event.currentTarget.currentTime = end
          }}
          onPlaying={event => {
            cancelAnimationFrame(frame.current)
            stopAtEnd(event.currentTarget)
          }}
          onPlay={e => {
            cancelAnimationFrame(frame.current)
            const v = e.currentTarget
            if (v.currentTime >= moment.end || v.currentTime < moment.start) v.currentTime = moment.start
          }} />
        {failed && <p role="alert">The original cut could not be played.</p>}
      </DialogContent>
    </Dialog>
  )
}

function HistoryList({ projectId, pause, row, busy, save }: Pick<Props, 'projectId' | 'pause' | 'row' | 'busy' | 'save'>) {
  const history = useChoiceHistory(projectId, row.id)
  return (
    <div className="space-y-3 border-t pt-3">
      {history.isPending && <p>Loading history…</p>}
      {history.error && <p role="alert">{history.error.message}</p>}
      {history.data?.map(item => (
        <div className="space-y-1 text-sm" key={item.version}>
          <p className="text-xs text-muted-foreground">
            v{item.version} · {item.action} · {item.speaker} · {new Date(item.created_at).toLocaleString()}
          </p>
          <p>{item.choice.subject} · {importance[item.choice.strength]} · {scope(item.choice.moment)}</p>
          <p>{item.choice.intent}</p>
          {item.choice.source_turn && <blockquote>{item.choice.source_turn}</blockquote>}
          {item.choice.alternatives.length > 0 && <p>Also considered · {item.choice.alternatives.join(' · ')}</p>}
          <p className="text-muted-foreground">{item.choice.reason}</p>
          {item.version < row.version && (
            <div className="flex flex-wrap gap-1">
              <Replay pause={pause} projectId={projectId} row={item} />
              <Button variant="outline" size="sm" disabled={busy || row.locked}
                onClick={() => save({ row, revision: { action: 'restore', restore_version: item.version } })}>
                Restore v{item.version}
              </Button>
            </div>
          )}
        </div>
      ))}
    </div>
  )
}

export function ChoiceEntry({ projectId, row, all, busy, edit, save, jump, pause }: Props) {
  const [history, setHistory] = useState(false)
  const [confirm, setConfirm] = useState(false)
  const c = row.choice
  const related = all.filter(item => row.overlaps.includes(item.id))
  const action = row.locked ? 'unlock' : 'lock'
  const label = row.locked ? 'Unlock' : 'Lock'
  return (
    <article className="space-y-2 rounded-lg border border-l-2 border-l-sky-400/70 bg-muted/20 p-3 text-sm [overflow-wrap:anywhere]">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-xs text-sky-700 dark:text-sky-300">{scope(row.resolved ?? c.moment)}</span>
        <strong className="font-medium">{c.subject}</strong>
        <Badge variant="secondary">{importance[c.strength]}</Badge>
        {row.locked && <Badge variant="outline"><LockKeyhole /> Locked</Badge>}
        {!row.active && !row.branch_of && <Badge variant="outline">Inactive</Badge>}
        {row.branch_of && <Badge variant="outline">{row.active ? 'Active branch' : 'Inactive branch'}</Badge>}
      </div>
      <p className="whitespace-pre-wrap font-medium">{c.intent}</p>
      <p className="text-muted-foreground">{c.reason}</p>
      {c.source_turn && <blockquote className="border-l pl-2 italic">{c.source_turn}</blockquote>}
      {c.alternatives.length > 0 && <p>Also considered · {c.alternatives.join(' · ')}</p>}
      {row.status === 'unresolved' && (
        <p className="text-amber-700 dark:text-amber-300">Needs review · No unique match in this cut. Original timing shown.</p>
      )}
      {related.length > 0 && (
        <details className="text-xs">
          <summary className="cursor-pointer text-amber-700 dark:text-amber-300">Review overlapping choices ({related.length})</summary>
          {related.map(item => <p key={item.id} className="mt-2">
            {scope(item.resolved ?? item.choice.moment)} · {importance[item.choice.strength]} · {item.choice.intent}
            {' — '}{item.choice.reason}{item.locked ? ' (locked)' : ''}
          </p>)}
        </details>
      )}
      <div className="flex flex-wrap gap-1">
        {jump && row.resolved && (
          <Button variant="ghost" size="sm" onClick={() => jump(row.resolved!.start)}>Jump to moment</Button>
        )}
        <Replay pause={pause} projectId={projectId} row={row} />
        <Button disabled={busy || row.locked} variant="ghost" size="sm" onClick={edit}>Edit</Button>
        {row.active && <Button disabled={busy} variant="ghost" size="sm" onClick={() => setConfirm(!confirm)}>{label}</Button>}
        {row.active ? (
          <Button disabled={busy} variant="ghost" size="sm"
            onClick={() => save({ row, revision: { action: 'branch' } })}>Branch</Button>
        ) : (
          <Button disabled={busy} variant="ghost" size="sm"
            onClick={() => save({ row, revision: { action: 'activate' } })}>{row.branch_of ? 'Activate branch' : 'Restore choice'}</Button>
        )}
        <Button variant="ghost" size="sm" aria-expanded={history} onClick={() => setHistory(!history)}>
          <History />History
        </Button>
      </div>
      {confirm && (
        <div className="flex flex-wrap items-center gap-2 rounded-md border p-2">
          <span className="flex-1 text-xs">{row.locked
            ? 'Allow changes to this choice again? Asset locks stay in place.'
            : 'Protect this choice from edits and restores until you explicitly unlock it?'}</span>
          <Button size="sm" variant="outline" onClick={() => setConfirm(false)}>Cancel</Button>
          <Button size="sm" disabled={busy} onClick={() => {
            setConfirm(false)
            save({ row, revision: { action } })
          }}>Confirm {action}</Button>
        </div>
      )}
      {history && <HistoryList pause={pause} projectId={projectId} row={row} busy={busy} save={save} />}
    </article>
  )
}
