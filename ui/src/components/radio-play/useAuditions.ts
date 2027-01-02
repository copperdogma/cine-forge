import { useEffect, useRef, useState } from 'react'
import { toast } from 'sonner'
import { getAssetFileUrl } from '@/lib/api/assets'
import { selectedTake, type ReadBook, type ReadLine, type ReadScene, type Take } from '@/lib/casting'

export function exchange(book: ReadBook, scene: ReadScene, line: ReadLine, audition: Take) {
  const spoken = scene.lines.filter(l => l.status !== 'action')
  const index = spoken.findIndex(l => l.id === line.id)
  if (index < 0) return []
  return spoken.slice(Math.max(0, index - 2), index + 3)
    .map(l => l.id === line.id ? audition : selectedTake(book, l))
    .filter((take): take is Take => !!take)
}

export function useAuditions(projectId: string) {
  const player = useRef<HTMLAudioElement | null>(null)
  const [playing, setPlaying] = useState<string>()
  const [active, setActive] = useState<string>()
  function stop() {
    const audio = player.current
    player.current = null
    audio?.pause()
    setPlaying(undefined)
    setActive(undefined)
  }
  useEffect(() => {
    function quiet(e: Event) {
      if (e.target !== player.current) stop()
    }
    document.addEventListener('play', quiet, true)
    return () => {
      document.removeEventListener('play', quiet, true)
      player.current?.pause()
      player.current = null
    }
  }, [])
  function play(id: string, takes: Take[]) {
    stop()
    if (playing === id || !takes.length) return
    document.querySelector<HTMLAudioElement>('audio[data-audition-preview]')?.pause()
    const audio = new Audio()
    player.current = audio
    setPlaying(id)
    let next = 0
    function advance() {
      if (audio !== player.current) return
      const take = takes[next++]
      if (!take) { stop(); return }
      setActive(take.id)
      audio.src = getAssetFileUrl(projectId, take.media)
      void audio.play().catch(() => {
        if (audio === player.current) {
          stop()
          toast.error('Cannot play this recording. Check the project media.')
        }
      })
    }
    audio.onended = advance
    advance()
  }
  return { play, stop, playing, active }
}

export type Auditions = ReturnType<typeof useAuditions>
