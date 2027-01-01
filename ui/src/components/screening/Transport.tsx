import { useEffect, useRef, useState, type RefObject } from 'react'
import { Button } from '@/components/ui/button'
import type { Moment } from '@/lib/directorial-intent'

type Preview = { moment: Moment, skip: boolean }
interface Props {
  videoRef: RefObject<HTMLVideoElement | null>
  scenes: Moment[]
  preview: Preview | null
  clear: () => void
}

export function Transport({ videoRef, scenes, preview, clear }: Props) {
  const [loop, setLoop] = useState<Moment | null>(null)
  const home = useRef<number | null>(null)
  useEffect(() => {
    const v = videoRef.current
    if (!v || !preview) return
    home.current ??= v.currentTime
    const { moment, skip } = preview
    v.currentTime = skip ? Math.max(0, moment.start - 1.5) : moment.start
    void v.play().catch(() => {})
  }, [preview, videoRef])
  useEffect(() => {
    const v = videoRef.current
    if (!v || (!preview && !loop)) return
    const tick = () => {
      if (v.seeking || (v.paused && !v.ended)) return
      const t = v.currentTime
      if (preview) {
        const { moment, skip } = preview
        if (skip && t >= moment.start && t < moment.end) v.currentTime = moment.end
        if (t >= moment.end + (skip ? 1.5 : 0)) v.pause()
      } else if (loop && (t >= loop.end || v.ended)) {
        v.currentTime = loop.start
        void v.play().catch(() => {})
      }
    }
    const timer = window.setInterval(tick, 25)
    return () => clearInterval(timer)
  }, [preview, loop, videoRef])
  if (preview) return (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      {preview.skip ? 'Preview without the selected interval' : 'Replaying selection'}
      <Button size="sm" variant="outline" onClick={() => {
        const v = videoRef.current
        if (v && home.current !== null) { v.pause(); v.currentTime = home.current }
        home.current = null
        clear()
      }}>Return to film</Button>
    </div>
  )
  return (
    <Button size="sm" variant="outline" aria-pressed={!!loop} disabled={!scenes.length}
      onClick={() => {
        const t = videoRef.current?.currentTime ?? 0
        setLoop(loop ? null : scenes.find(s => s.start <= t && t < s.end) ?? scenes.at(-1) ?? null)
      }}>{loop ? 'Stop looping' : 'Loop scene'}</Button>
  )
}
