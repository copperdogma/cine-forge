import { useEffect, useEffectEvent, useRef, useState } from 'react'
import { Pause, Play, Repeat, Volume2 } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { candidateTime, clock, contextRange, focusRange, syncFollower, type Interval } from './comparison'

interface Props extends Interval {
  originalUrl: string
  candidateUrl: string
  focus?: Interval
  onTime: (cutSeconds: number) => void
  onReady?: (ready: boolean) => void
}

function useComparison({ start, end, focus, onTime }: Props) {
  const slot = { start, end }
  const selected = focusRange(slot, focus)
  const original = useRef<HTMLVideoElement>(null)
  const candidate = useRef<HTMLVideoElement>(null)
  const [time, setTime] = useState(selected.start)
  const [playing, setPlaying] = useState(false)
  const [loop, setLoop] = useState(false)
  const [duration, setDuration] = useState(0)
  const [loaded, setLoaded] = useState(false)
  const [failed, setFailed] = useState(false)
  const context = contextRange(slot, duration || end)
  const ready = !!duration && loaded && !failed
  // Container padding after the final slot is not an adjacent scene.
  function offset(t: number) {
    if (duration <= end + .1 && t >= end) return end - start
    return candidateTime(slot, t)
  }
  const outside = offset(time) === null

  function fail(error?: unknown) {
    if (error instanceof DOMException && error.name === 'AbortError') return
    original.current?.pause()
    candidate.current?.pause()
    setFailed(true)
  }
  function update(t: number, run: boolean) {
    setTime(t)
    onTime(t)
    const video = candidate.current
    if (video) syncFollower(video, offset(t), run && t < end)?.catch(fail)
  }
  function seek(t: number) {
    if (original.current) original.current.currentTime = t
    update(t, false)
  }
  function playFrom(t: number) {
    seek(t)
    void original.current?.play().catch(fail)
  }
  const tick = useEffectEvent(() => {
    const video = original.current
    if (!video || video.seeking) return
    const t = video.currentTime
    if (loop && (t >= selected.end || video.ended)) playFrom(selected.start)
    else if (t >= context.end || video.ended) {
      video.pause()
      setPlaying(false)
      update(t, false)
    } else update(t, !video.paused && video.readyState >= 3)
  })
  useEffect(() => {
    if (!playing) return
    let id: number
    function draw() {
      tick()
      id = requestAnimationFrame(draw)
    }
    id = requestAnimationFrame(draw)
    return () => cancelAnimationFrame(id)
  }, [playing])
  useEffect(() => {
    const master = original.current
    const other = candidate.current
    function outsidePlayback(event: Event) {
      if (event.target !== master && event.target !== other) master?.pause()
    }
    document.addEventListener('play', outsidePlayback, true)
    return () => {
      document.removeEventListener('play', outsidePlayback, true)
      master?.pause()
      other?.pause()
    }
  }, [])
  return { time, playing, loop, ready, outside, context, selected, original, candidate, failed,
    setPlaying, setLoop, setDuration, setLoaded, fail, seek, update, playFrom }
}

function ComparisonPlayer(props: Props) {
  const { original, candidate, ...p } = useComparison(props)
  const [side, setSide] = useState<'Original' | 'Candidate'>('Candidate')
  const audio = p.outside ? 'Original' : side
  const report = useEffectEvent((ready: boolean) => props.onReady?.(ready))
  useEffect(() => {
    report(p.ready)
    return () => report(false)
  }, [p.ready])
  function togglePlay() {
    const video = original.current
    if (!video) return
    if (!video.paused) video.pause()
    else if (video.ended || p.time >= p.context.end) p.playFrom(props.start)
    else void video.play().catch(p.fail)
  }
  return (
    <div className="min-w-0 space-y-2">
      <div className="relative grid grid-cols-1 gap-2 md:grid-cols-2">
        <div className={cn('relative aspect-video overflow-hidden rounded-lg bg-black',
          side === 'Candidate' && !p.outside && 'opacity-0 md:opacity-100')}>
          <video ref={original} aria-label="Original cut" preload="auto" playsInline
            className="h-full w-full" src={props.originalUrl} muted={audio !== 'Original'}
            onError={() => p.fail()} onLoadedData={e => {
              p.setDuration(e.currentTarget.duration)
              p.seek(p.selected.start)
            }}
            onPlaying={() => p.setPlaying(true)}
            onPause={e => {
              if (e.currentTarget.ended && p.loop) {
                p.playFrom(p.selected.start)
                return
              }
              p.setPlaying(false)
              p.update(e.currentTarget.currentTime, false)
            }}
          />
          <span className="absolute top-2 left-2 rounded bg-black/80 px-2 py-1 text-xs text-white">
            {p.outside ? 'Adjacent footage' : 'Original'}
          </span>
        </div>
        <div className={cn('absolute inset-0 aspect-video overflow-hidden rounded-lg bg-black md:relative',
          (side === 'Original' || p.outside) && 'pointer-events-none opacity-0 md:opacity-100')}>
          <video ref={candidate} aria-label="Candidate clip" preload="auto" playsInline
            className="h-full w-full" src={props.candidateUrl} muted={audio !== 'Candidate'}
            onError={() => p.fail()} onLoadedData={() => {
              p.setLoaded(true)
              p.update(p.time, false)
            }} />
          <span className="absolute top-2 left-2 rounded bg-black/80 px-2 py-1 text-xs text-white">Candidate</span>
          {p.outside && <div className="absolute inset-0 grid place-items-center bg-black text-xs text-white">
            Same adjacent footage
          </div>}
        </div>
      </div>
      {p.failed && <p role="alert" className="text-sm text-destructive">Cannot play both takes. Check the media and reopen this comparison.</p>}
      <div className="flex items-center gap-2 text-xs tabular-nums">
        <Button type="button" variant="ghost" size="icon-sm" disabled={!p.ready} onClick={togglePlay}
          aria-label={p.playing ? 'Pause comparison' : 'Play comparison'}>
          {p.playing ? <Pause /> : <Play />}
        </Button>
        {clock(p.time)}
        <input type="range" aria-label="Comparison time" min={p.context.start} max={p.context.end}
          step="0.01" value={p.time} disabled={!p.ready} className="min-w-0 flex-1 accent-primary"
          onChange={e => {
            original.current?.pause()
            p.setLoop(false)
            p.seek(e.target.valueAsNumber)
          }} />
        {clock(p.context.end)}
      </div>
      <div className="flex flex-wrap items-center gap-1">
        {(['Original', 'Candidate'] as const).map(take =>
          <Button key={take} type="button" size="sm" variant={side === take ? 'default' : 'outline'}
            aria-pressed={side === take} onClick={() => setSide(take)}>
            {audio === take && <Volume2 aria-label="Active audio" />}
            {take}
          </Button>)}
        <Button type="button" size="sm" variant={p.loop ? 'secondary' : 'ghost'} disabled={!p.ready}
          aria-pressed={p.loop} onClick={() => {
            p.setLoop(!p.loop)
            if (!p.loop) p.playFrom(p.selected.start)
          }}><Repeat />{p.loop ? 'Stop looping' : props.focus ? 'Loop moment' : 'Loop clip'}</Button>
        {(p.context.start < props.start || p.context.end > props.end + .1) &&
          <Button type="button" size="sm" variant="ghost" disabled={!p.ready}
            onClick={() => { p.setLoop(false); p.playFrom(p.context.start) }}>Play with neighbors</Button>}
      </div>
    </div>
  )
}

export function TakeComparison(props: Props) {
  const key = [props.originalUrl, props.candidateUrl, props.start, props.end, props.focus?.start, props.focus?.end]
  return <ComparisonPlayer key={JSON.stringify(key)} {...props} />
}
