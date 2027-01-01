import { useEffect, useRef, useState, type RefObject } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import type { Moment } from '@/lib/directorial-intent'
import { ScreeningClock } from '@/lib/screening-clock'
import {
  savedScreenings, submitScreening, type Note, type Purpose, type Screening,
} from '@/lib/screening'

export interface ScreeningProps {
  projectId: string
  cutVersion: number
  captureEnd: number
  scenes: Moment[]
  videoRef: RefObject<HTMLVideoElement | null>
}

const drafts = new Map<string, Screening>()
const empty: Screening = { notes: [], proposals: [] }

function useSharingGrant() {
  const [since, setSince] = useState(Infinity)
  return {
    enabled: Number.isFinite(since),
    set: (enabled: boolean) => setSince(enabled ? performance.now() : Infinity),
    covers: (onset: number) => onset >= since,
  }
}

export function useScreening({ projectId, cutVersion, captureEnd, videoRef }: ScreeningProps) {
  const key = JSON.stringify([projectId, cutVersion])
  const [clock] = useState(() => new ScreeningClock(cutVersion, captureEnd))
  const [draft, setDraft] = useState(() => drafts.get(key) ?? empty)
  const current = useRef(draft)
  const [target, setTarget] = useState<Moment | null>(null)
  const frames = useSharingGrant()
  const handsFree = useSharingGrant()
  const [busy, setBusy] = useState(false)
  const pending = useRef(false)
  const addressedTurns = useRef(new Set<string>())
  const mounted = useRef(false)
  useEffect(() => {
    mounted.current = true
    return () => { mounted.current = false }
  }, [])
  const [error, setError] = useState('')
  const [reply, setReply] = useState('')
  const [review, setReview] = useState(false)
  const client = useQueryClient()
  const queryKey = ['screenings', projectId, cutVersion]
  const history = useQuery({ queryKey, queryFn: () => savedScreenings(projectId, cutVersion) })
  useEffect(() => videoRef.current ? clock.attach(videoRef.current) : undefined, [clock, videoRef])
  useEffect(() => {
    if (!draft.notes.length) return
    function warn(e: BeforeUnloadEvent) { e.preventDefault(); e.returnValue = true }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [draft.notes.length])

  function update(value: Screening) {
    current.current = value
    if (value.notes.length) drafts.set(key, value)
    else drafts.delete(key)
    setDraft(value)
  }
  function pin(moment: Moment | null) {
    clock.target(moment, videoRef.current?.currentTime ?? 0)
    setTarget(moment)
  }
  async function send(purpose: Purpose, notes = current.current.notes, voice = false, includeFrames = frames.enabled) {
    if (pending.current) { setError('Still waiting for a reply. Your note is in review.'); return }
    if (notes.some(n => n.needsTime)) { setError('Check the missing timing in Review first.'); return }
    setError('')
    pending.current = true
    setBusy(true)
    try {
      const sent = new Set(notes.map(n => n.id))
      const proposals = current.current.proposals.filter(p => sent.has(p.note_id))
      const result = await submitScreening(projectId, notes, purpose, includeFrames, proposals)
      void client.invalidateQueries({ queryKey })
      if (!mounted.current) return
      const answer = purpose === 'save' ? undefined : result.notes.at(-1)
      if (answer) {
        setReply(answer.text)
        if (voice) addressedTurns.current.add(answer.id)
        const kept = current.current.proposals.filter(p => !sent.has(p.note_id))
        update({ notes: [...current.current.notes, answer], proposals: [...kept, ...result.proposals] })
      } else setReply('Transcript saved in this project.')
      if (purpose === 'review') setReview(true)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Your draft is intact. Please retry.')
    } finally {
      pending.current = false
      setBusy(false)
    }
  }
  function append(notes: Note[]) {
    update({ ...current.current, notes: [...current.current.notes, ...notes] })
  }
  function typed(text: string, ask: boolean, at: number) {
    const note = clock.note(text, at, 'typed')
    append([note])
    if (ask) void send('ask', current.current.notes.slice(-30))
  }
  function spoken(lines: {text: string, at: number}[], automatic: boolean) {
    const notes = lines.map(line => clock.note(line.text, line.at, 'microphone'))
    append(notes)
    if (!automatic || !handsFree.enabled) return
    const addressed = notes.filter((n, i) => handsFree.covers(lines[i].at) && !n.needsTime && /^(?:hey[ ,]+)?assistant\b/i.test(n.text))
    if (!addressed.length) return
    if (pending.current) {
      setError('Still waiting for a reply. Your new question is in review and was not sent.')
      return
    }
    for (const note of addressed) addressedTurns.current.add(note.id)
    const conversation = current.current.notes.filter(n => addressedTurns.current.has(n.id))
    void send('ask', conversation.slice(-30), true, lines.every(line => frames.covers(line.at)))
  }
  return { draft, update, typed, spoken, history, pin, target,
    frames: frames.enabled, setFrames: frames.set, handsFree: handsFree.enabled, setHandsFree: handsFree.set,
    busy, error, reply, review, setReview, send,
    reset: () => { update(empty); pin(null); setReply(''); setError(''); setReview(false) } }
}
