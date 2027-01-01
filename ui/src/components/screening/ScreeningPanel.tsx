import { useRef, useState } from 'react'
import { MessagesSquare } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { scope, type Moment } from '@/lib/directorial-intent'
import { Microphone } from './Microphone'
import { Review } from './Review'
import { Transport } from './Transport'
import { useScreening, type ScreeningProps } from './useScreening'

type Session = ReturnType<typeof useScreening>

function Composer({ session }: {session: Session}) {
  const [text, setText] = useState('')
  const start = useRef(0)
  function add(ask: boolean) {
    if (!text.trim()) return
    session.typed(text.trim(), ask, start.current)
    setText('')
  }
  return (
    <div className="space-y-2">
      <Input aria-label="Screening note" placeholder="What caught your attention?" maxLength={4000}
        value={text} onChange={e => {
          if (!text) start.current = performance.now()
          setText(e.target.value)
        }} onKeyDown={e => { if (e.key === 'Enter' && !e.nativeEvent.isComposing) {
          e.preventDefault()
          add(false)
        } }} />
      <div className="flex flex-wrap gap-2">
        <Button size="sm" disabled={!text.trim()} onClick={() => add(false)}>Add note</Button>
        <Button size="sm" variant="outline" disabled={!text.trim() || session.busy}
          onClick={() => add(true)}>Ask assistant</Button>
      </div>
      <p className="text-xs text-muted-foreground">
        Notes stay in this tab until saved or sent. Asking shares up to 30 recent turns with OpenAI.
        Sent discussions are kept in project history. Nothing edits the film automatically.
      </p>
      <details className="text-xs">
        <summary className="cursor-pointer">Assistant sharing options</summary>
        <label className="mt-2 flex items-start gap-2"><input type="checkbox" checked={session.frames}
          onChange={e => session.setFrames(e.target.checked)} />
          Include two stills near the latest remark with AI requests.</label>
        <label className="mt-2 flex items-start gap-2"><input type="checkbox" checked={session.handsFree}
          onChange={e => session.setHandsFree(e.target.checked)} />
          With automatic transcription, send remarks starting with “Assistant” to OpenAI for a reply.
          Includes up to 30 recent addressed turns and replies.</label>
      </details>
    </div>
  )
}

function Archive({ session }: {session: Session}) {
  const [confirm, setConfirm] = useState(false)
  const saved = session.history.data ?? []
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap gap-2">
        <Button variant="outline" size="sm" disabled={session.busy}
          onClick={() => void session.send('save')}>Save transcript</Button>
        <Button variant="outline" size="sm" disabled={session.busy}
          onClick={() => void session.send('review')}>Review with AI</Button>
        <Button variant="ghost" size="sm" disabled={session.busy}
          onClick={() => setConfirm(!confirm)}>{confirm ? 'Cancel' : 'Clear draft'}</Button>
      </div>
      {confirm && <div>Saved transcripts and notebook choices will remain.{' '}
        <Button variant="destructive" size="sm" onClick={session.reset}>Discard draft</Button></div>}
      <p className="text-xs text-muted-foreground">Save keeps a permanent project transcript.
        AI review also sends this draft to OpenAI for up to 40 suggestions. {saved.length} saved.</p>
    </div>
  )
}

export function ScreeningPanel(props: ScreeningProps) {
  const session = useScreening(props)
  const { draft, review, target } = session
  const [preview, setPreview] = useState<{moment: Moment, skip: boolean} | null>(null)
  const notes = draft.notes.length
  return (
    <section className="space-y-3 rounded-xl border bg-card p-3 text-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="flex items-center gap-2 font-semibold"><MessagesSquare className="size-4 text-primary" />
          Screening</h3>
        <Microphone projectId={props.projectId} cutVersion={props.cutVersion} onNotes={session.spoken} />
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <Transport preview={preview} clear={() => setPreview(null)} videoRef={props.videoRef} scenes={props.scenes}/>
        {target && <Button size="sm" variant="secondary" onClick={() => session.pin(null)}>Follow playhead</Button>}
        {notes > 0 && <Button size="sm" variant="outline" aria-expanded={review}
          onClick={() => session.setReview(!review)}>{review ? 'Hide notes' : 'Review notes'} ({notes})</Button>}
      </div>
      {target && <p className="text-xs text-primary">Discussing {scope(target)}</p>}
      <Composer session={session} />
      {session.busy && <p role="status">Working…</p>}
      {session.error && <p role="alert" className="text-destructive">{session.error}</p>}
      {session.reply && <p role="status" className="rounded-lg bg-muted p-3 whitespace-pre-wrap">{session.reply}</p>}
      {review && notes > 0 && <>
        <Archive session={session} />
        <fieldset disabled={session.busy} className="min-w-0">
          <Review {...draft} captureEnd={props.captureEnd} projectId={props.projectId}
            onPreview={(moment, skip) => {
              setPreview({moment, skip})
              props.videoRef.current?.scrollIntoView({ block: 'center' })
            }}
            onTarget={moment => { session.pin(moment); session.setReview(false) }}
            onChange={(notes, proposals) => session.update({notes, proposals})} />
        </fieldset>
      </>}
      {session.history.error && <p role="alert">{session.history.error.message}</p>}
      {!notes && !!session.history.data?.length && <details>
        <summary className="cursor-pointer">Saved discussions ({session.history.data.length})</summary>
        {session.history.data.map(item => <button key={item.transcript_id}
          className="block w-full truncate border-b py-2 text-left hover:underline"
          onClick={() => { session.update(item); session.setReview(true) }}>
          {new Date(item.created_at).toLocaleString()} · {item.notes[0]?.text}</button>)}
      </details>}
    </section>
  )
}
