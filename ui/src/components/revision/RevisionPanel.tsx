import { useRef, useState, type RefObject } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Clapperboard, RotateCcw } from 'lucide-react'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { revisionApi, type Trial } from '@/lib/render-revision'
import { RevisionForm } from './RevisionForm'
import { ReviewTrial } from './ReviewTrial'

interface Props {
  projectId: string
  cutVersion: number
  videoUrl: string
  videoRef: RefObject<HTMLVideoElement | null>
}

function CutLink({ project, version }: { project: string, version: number }) {
  return <Link className="font-medium underline" to={'/' + project + '/artifacts/final_output/project/' + version}>
    Open cut {version}
  </Link>
}

export function RevisionPanel({ projectId, cutVersion, videoUrl, videoRef }: Props) {
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [trial, setTrial] = useState<Trial>()
  const [startTime, setTime] = useState(0)
  const panel = useRef<HTMLElement>(null)
  const client = useQueryClient()
  const api = revisionApi(projectId, cutVersion)
  const key = ['render-revisions', projectId]
  const context = useQuery({ queryKey: [...key, cutVersion], queryFn: api.context, enabled: open })
  const history = useQuery({ queryKey: [...key, cutVersion, 'trials'], queryFn: api.trials, enabled: open })
  function refresh() {
    void client.invalidateQueries({ queryKey: key })
    void client.invalidateQueries({ queryKey: ['projects', projectId, 'artifacts'] })
  }
  const restore = useMutation({
    mutationFn: api.restore,
    onSuccess: ref => { refresh(); toast.success('Restored as cut ' + ref.version) },
  })
  function show(item?: Trial) {
    videoRef.current?.pause()
    setTime(videoRef.current?.currentTime ?? 0)
    setTrial(item)
    setOpen(true)
    requestAnimationFrame(() => panel.current?.scrollIntoView({ block: 'start' }))
  }
  const locked = busy || restore.isPending
  const previous = context.data?.restore_version
  const latest = context.data?.latest === cutVersion && !restore.data
  const currentVersion = restore.data?.version ?? context.data?.latest
  const error = context.error ?? history.error ?? restore.error
  return (
    <section ref={panel} className="@container min-w-0 scroll-mt-12 space-y-3 rounded-xl border bg-card p-3 text-sm [overflow-wrap:anywhere]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="flex items-center gap-2 font-semibold"><Clapperboard className="size-4" /> Take comparison</h3>
        <Button variant="outline" size="sm" disabled={locked} aria-expanded={open}
          onClick={() => open ? setOpen(false) : show()}>
          {open ? 'Close comparison' : 'Try another take'}
        </Button>
      </div>
      {open && <>
        {error && <p role="alert" className="text-destructive">{error.message}</p>}
        {context.isPending && <p role="status">Loading the cut…</p>}
        {context.data && <>
          <div className="flex flex-wrap items-center gap-2">
            {history.data?.length ? <select aria-label="Take history" disabled={locked}
              className="h-9 min-w-0 max-w-full flex-1 rounded-md border bg-background px-2"
              value={trial?.candidate.id ?? ''} onChange={e => show(history.data.find(t => t.candidate.id === e.target.value))}>
              <option value="">{latest ? 'Plan a new take' : 'Choose a take'}</option>
              {history.data.map(({ candidate, review }) => (
                <option value={candidate.id} key={candidate.id}>
                  Clip {candidate.plan.slot.index + 1} · {candidate.plan.request.change.slice(0, 64)}
                  {' · '}{review?.cut_version ? 'Cut ' + review.cut_version : review ? 'Reviewed' : 'Needs review'}
                  {' · '}{candidate.id.slice(-6)}
                </option>
              ))}
            </select> : null}
            {latest && previous && <Button variant="outline" size="sm" disabled={locked} onClick={() => restore.mutate(previous)}>
              <RotateCcw /> Restore cut {previous}
            </Button>}
          </div>
          {!latest && currentVersion && trial?.review?.cut_version !== currentVersion && <p className="text-muted-foreground">
            This is an earlier cut. <CutLink project={projectId} version={currentVersion} />
          </p>}
          <fieldset className="min-w-0" disabled={restore.isPending}>
          {trial ? <ReviewTrial key={trial.candidate.id} trial={trial} latest={latest} projectId={projectId}
            originalUrl={videoUrl} onBusy={setBusy} onReviewed={result => {
              setTrial({ ...trial, review: result })
              refresh()
            }} /> : latest && <RevisionForm context={context.data} projectId={projectId} cutVersion={cutVersion}
              startTime={startTime} onBusy={setBusy} onCreated={candidate => {
                show({ candidate, review: null })
                refresh()
              }} />}
          </fieldset>
        </>}
      </>}
    </section>
  )
}
