import { useEffect, useState, type RefObject } from 'react'
import { BookmarkPlus, NotebookPen, Plus } from 'lucide-react'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { timecode, useChoices, useSaveDirection, type Change, type ChoiceInput, type ChoiceView } from '@/lib/directorial-intent'
import { ChoiceEntry } from './ChoiceEntry'
import { MomentEditor } from './MomentEditor'

interface Props {
  projectId: string
  captureEnd?: number
  cutVersion?: number
  videoRef?: RefObject<HTMLVideoElement | null>
}

const blank: ChoiceInput = {
  subject: '', intent: '', reason: '', strength: 'preferred',
  moment: null, alternatives: [], source_turn: null,
}

function seek(video: HTMLVideoElement, start: number) {
  video.pause()
  video.currentTime = start
  video.scrollIntoView({ block: 'center' })
}

function ChoicePanel({ projectId, cutVersion, videoRef, captureEnd = Infinity }: Props) {
  const { data = [], error, isPending } = useChoices(projectId, cutVersion)
  const save = useSaveDirection(projectId)
  const [filter, search] = useState('')
  const [editor, open] = useState<{ initial: ChoiceInput, row?: ChoiceView } | null>(null)
  const [here, setHere] = useState(false)
  const [playhead, setPlayhead] = useState(0)
  useEffect(() => {
    const video = videoRef?.current
    if (!here || !video) return
    const sync = () => setPlayhead(video.currentTime)
    sync()
    video.addEventListener('timeupdate', sync)
    return () => video.removeEventListener('timeupdate', sync)
  }, [videoRef, here])
  const rows = data.filter(row => !here || (row.active && (row.status === 'project'
    || (row.resolved && row.resolved.start <= playhead && playhead < row.resolved.end))))
    .filter(({ choice, locked, status }) =>
    [choice.subject, choice.intent, choice.reason, choice.strength, locked ? 'locked' : '', status]
      .join(' ').toLowerCase().includes(filter.toLowerCase().trim()))
  function commit(change: Change) {
    save.mutate(change, {
      onSuccess: result => {
        open(null)
        search('')
        setHere(false)
        toast.success(result.action === 'branch' ? 'Branch created. Activate it when ready.' : 'Choice saved')
      },
      onError: err => toast.error(err.message),
    })
  }
  function markMoment() {
    const video = videoRef?.current
    if (!video || !cutVersion || !Number.isFinite(video.duration) || !video.duration) {
      toast.error('Load the cut before marking a moment.')
      return
    }
    video.pause()
    const limit = Math.min(video.duration, captureEnd)
    const start = video.currentTime < limit ? video.currentTime : Math.max(0, limit - 1)
    const moment = { cut_version: cutVersion, start, end: Math.min(limit, start + 1) }
    open({ initial: { ...blank, moment } })
  }
  function jump(start: number) {
    const video = videoRef?.current
    if (video) seek(video, start)
  }
  return (
    <section className="min-w-0 space-y-3 rounded-xl border border-border/70 bg-card p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="flex items-center gap-2 font-semibold">
          <NotebookPen className="size-4 text-sky-400" />{videoRef ? 'Director’s choices' : 'Director’s notebook'}
        </h3>
        {!editor && (videoRef
          ? <Button size="sm" disabled={save.isPending} onClick={markMoment}><BookmarkPlus /> Mark a moment</Button>
          : <Button size="sm" disabled={save.isPending} onClick={() => open({ initial: blank })}><Plus /> New project choice</Button>)}
      </div>
      {error && <p role="alert">{error.message}</p>}
      {isPending && <p className="text-sm text-muted-foreground">Loading choices…</p>}
      {editor ? (
        <MomentEditor captureEnd={captureEnd} initial={editor.initial} busy={save.isPending} cancel={() => open(null)}
          videoRef={videoRef} cutVersion={cutVersion}
          submit={choice => commit(editor.row
            ? { row: editor.row, revision: { action: 'edit', choice } } : { create: choice })} />
      ) : (
        <>
          {!isPending && !error && !data.length && <p className="text-sm text-muted-foreground">
            {videoRef ? 'Pause on a performance to remember what matters and why.'
              : 'Save direction for the whole film or mark a moment in Final Output.'}
          </p>}
          {videoRef && data.length > 0 && (
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={here} onChange={e => setHere(e.target.checked)} />
              {here ? 'Applies at ' + timecode(playhead) : 'Only choices at the playhead'}
            </label>
          )}
          {data.length > 0 && <Input type="search" aria-label="Search choices" placeholder="Search choices"
            value={filter} onChange={e => search(e.target.value)} />}
          {data.length > 0 && !rows.length && <p className="text-sm">No matching choices.</p>}
          {rows.map(row => <ChoiceEntry key={row.id + row.version} projectId={projectId} row={row} all={data}
            edit={() => open({ row, initial: row.choice })} busy={save.isPending} save={commit}
            pause={() => videoRef?.current?.pause()} jump={videoRef ? jump : undefined} />)}
        </>
      )}
    </section>
  )
}

export function DirectorChoices(props: Props) {
  return <ChoicePanel key={props.projectId + '/' + props.cutVersion} {...props} />
}
