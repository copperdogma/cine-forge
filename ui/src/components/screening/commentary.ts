import { requestFormData } from '@/lib/api/core'
import { closeMic, micType, recordMic, type Clip } from './recording'

type Segment = { text: string, start: number, end: number }
export type Notes = (notes: { text: string, at: number }[], automatic: boolean) => void

// Keep raw audio in this tab only. Reopening the same cut can recover a draft,
// but never restores mic access, automatic sending or a stale playhead mapping.
const drafts = new Map<string, Clip[]>()
const maxBytes = 96 * 1024 * 1024

type Snapshot = {
  status: 'off' | 'requesting' | 'recording' | 'stopping'
  error?: string
  sending: boolean
  automatic: boolean
  count: number
  nearLimit: boolean
}

export class Commentary {
  private project: string
  private clips: Clip[]
  private listener?: () => void
  private session?: symbol
  private stopMic?: (drop?: boolean, error?: string) => void
  private upload?: AbortController
  private state: Snapshot = { status: 'off', sending: false, automatic: false, count: 0, nearLimit: false }

  constructor(project: string, version: number) {
    this.project = project
    const key = JSON.stringify([project, version])
    this.clips = drafts.get(key) ?? []
    drafts.set(key, this.clips)
    this.update({})
  }

  private update(change: Partial<Snapshot>) {
    const bytes = this.clips.reduce((n, clip) => n + clip.blob.size, 0)
    this.state = { ...this.state, ...change, count: this.clips.length, nearLimit: bytes >= maxBytes * .8 }
    if (bytes >= maxBytes && this.state.status === 'recording') {
      this.stopMic?.(false, 'Local audio is full. Transcribe or discard it to continue.')
    }
    this.listener?.()
  }

  snapshot = () => this.state

  subscribe = (listener: () => void) => {
    this.listener = listener
    const warn = (event: BeforeUnloadEvent) => {
      if (this.clips.length || this.state.status === 'recording') {
        event.preventDefault()
        event.returnValue = true
      }
    }
    const leave = () => {
      this.session = undefined
      this.stopMic?.()
      this.upload?.abort()
      this.upload = undefined
      for (const clip of this.clips) clip.at = -1
      this.update({ status: 'off', automatic: false, sending: false })
    }
    window.addEventListener('beforeunload', warn)
    window.addEventListener('pagehide', leave)
    return () => {
      this.listener = undefined
      window.removeEventListener('pagehide', leave)
      window.removeEventListener('beforeunload', warn)
      leave()
    }
  }

  async start(automatic: boolean, deliver: Notes) {
    if (this.state.status !== 'off' || this.clips.length) return
    const type = micType()
    if (!navigator.mediaDevices?.getUserMedia || !type) {
      this.update({ error: 'Mic recording needs a supported browser on HTTPS or localhost. You can still type.' })
      return
    }
    const session = this.session = Symbol()
    this.update({ status: 'requesting', automatic, error: undefined })
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 },
        video: false,
      })
      if (this.session !== session) return closeMic(stream)
      this.update({ status: 'recording' })
      this.stopMic = recordMic(stream, type, clip => {
        const current = this.session === session
        this.clips.push(current ? clip : { ...clip, at: -1 })
        this.update({})
        if (current && this.state.automatic) void this.send(deliver, true)
      }, error => {
        if (this.session !== session) return
        this.stopMic = undefined
        this.update({ status: 'off', automatic: false, error: error ?? this.state.error })
      })
    } catch {
      if (this.session === session) this.update({
        status: 'off', automatic: false,
        error: 'Couldn’t access the microphone. Check device permissions or type a note.',
      })
    }
  }

  stop() {
    if (this.state.status === 'requesting') {
      this.session = undefined
      this.update({ status: 'off', automatic: false })
    } else if (this.state.status === 'recording') {
      this.update({ status: 'stopping' })
      this.stopMic?.()
    }
  }

  discard() {
    this.session = undefined
    this.stopMic?.(true)
    this.upload?.abort()
    this.upload = undefined
    this.clips.length = 0
    this.update({ status: 'off', sending: false, automatic: false, error: undefined })
  }

  async send(deliver: Notes, automatic = false) {
    if (this.upload || !this.clips.length) return
    const controller = this.upload = new AbortController()
    this.update({ sending: true, error: undefined })
    try {
      while (this.clips.length) {
        const clip = this.clips[0]
        const form = new FormData()
        form.append('audio', clip.blob, clip.blob.type.includes('mp4') ? 'mic.mp4' : 'mic.webm')
        const url = '/api/projects/' + encodeURIComponent(this.project) + '/screenings/transcribe'
        const { segments } = await requestFormData<{ segments: Segment[], timing: 'clip' }>(
          url, form, { method: 'POST', signal: controller.signal },
        )
        if (controller.signal.aborted) return
        const notes = segments.filter(s => s.text.trim()).map(s => ({
          text: s.text.trim(),
          at: clip.at,
        }))
        if (notes.length) deliver(notes, automatic)
        this.clips.shift()
        this.update({})
      }
    } catch (error) {
      if (!controller.signal.aborted) {
        this.update({ automatic: false })
        this.stop()
        const message = error instanceof Error ? error.message : 'Transcription failed.'
        this.update({ error: message + ' Remaining audio is in this tab. Retry or discard it.' })
      }
    } finally {
      if (this.upload === controller) {
        this.upload = undefined
        this.update({ sending: false })
      }
    }
  }
}
