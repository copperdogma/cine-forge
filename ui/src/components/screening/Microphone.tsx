import { useLayoutEffect, useRef, useState, useSyncExternalStore } from 'react'
import { Mic, MicOff, Square, Trash2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Commentary, type Notes } from './commentary'

type Props = {
  projectId: string
  cutVersion: number
  onNotes: Notes
}

function MicrophoneControls({ projectId, cutVersion, onNotes }: Props) {
  const [audio] = useState(() => new Commentary(projectId, cutVersion))
  const { status, error, count, sending, automatic, nearLimit } = useSyncExternalStore(
    audio.subscribe, audio.snapshot,
  )
  const [setup, setSetup] = useState(false)
  const [autoSend, setAutoSend] = useState(false)
  const receiver = useRef(onNotes)
  useLayoutEffect(() => { receiver.current = onNotes }, [onNotes])
  const deliver: Notes = (notes, live) => receiver.current(notes, live)
  const ready = status === 'off' && !sending && !count

  return (
    <div className="min-w-0 space-y-2 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        {ready && (
          <Button type="button" size="sm" variant="outline" aria-expanded={setup}
            onClick={() => { setAutoSend(false); setSetup(!setup) }}>
            <MicOff /> {setup ? 'Cancel' : 'Mic off'}
          </Button>
        )}
        {status === 'requesting' && (
          <Button type="button" size="sm" variant="outline" onClick={() => audio.stop()}>
            Cancel mic request
          </Button>
        )}
        {(status === 'recording' || status === 'stopping') && (
          <>
            <span role="status" className="flex items-center gap-1 font-medium text-red-700 dark:text-red-300">
              <Mic className="size-4" />{status === 'stopping' ? 'Stopping…' : 'Recording'}
              {automatic ? ' · Auto-send on' : ' · Local only'}
            </span>
            <Button type="button" variant="outline" size="sm" onClick={() => audio.stop()}
              disabled={status === 'stopping'}><Square /> Stop</Button>
          </>
        )}
        {sending && <span role="status">Transcribing…</span>}
        {status === 'off' && count > 0 && !sending && (
          <Button type="button" size="sm" onClick={() => void audio.send(deliver)}>
            Send to OpenAI for transcription
          </Button>
        )}
        {(status === 'recording' || status === 'stopping' || count > 0 || sending) && (
          <Button size="sm" type="button" variant="ghost" onClick={() => audio.discard()}>
            <Trash2 /> Discard unsent
          </Button>
        )}
      </div>
      {setup && ready && (
        <div className="space-y-3 rounded-lg border p-3">
          <p>Use headphones to keep film audio out. The mic splits remarks at pauses and skips silence. Check quiet lines during review.</p>
          <p className="text-muted-foreground">
            Audio stays in this tab until you send or discard it. Reloading loses unsent audio.
            OpenAI processes sent audio. CineForge keeps no audio on the server.
            Transcripts are drafts until you save or ask.
          </p>
          <label className="flex items-start gap-2">
            <input className="mt-1" type="checkbox" checked={autoSend}
              onChange={e => setAutoSend(e.target.checked)} />
            <span>Automatically send audio to OpenAI for transcription as I speak.
              With voice addressing enabled, start a remark with “Assistant” to ask for a reply.</span>
          </label>
          <Button size="sm" type="button" onClick={() => {
            setSetup(false)
            void audio.start(autoSend, deliver)
          }}><Mic /> Start recording</Button>
        </div>
      )}
      {status === 'off' && count > 0 && !sending && (
        <p className="text-xs text-muted-foreground">
          Mic off. {count} local {count === 1 ? 'clip' : 'clips'} in this tab. Reloading loses unsent audio.
        </p>
      )}
      {nearLimit && <p role="status">Local audio storage is nearly full. Stop and transcribe soon.</p>}
      {error && <p role="alert" className="text-destructive">{error}</p>}
    </div>
  )
}

export function Microphone(props: Props) {
  return <MicrophoneControls key={props.projectId + '/' + props.cutVersion} {...props} />
}
