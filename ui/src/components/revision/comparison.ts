export type Interval = { start: number, end: number }

export function focusRange(slot: Interval, focus?: Interval) {
  if (!focus) return slot
  const start = Math.max(slot.start, focus.start)
  const end = Math.min(slot.end, focus.end)
  return start < end ? { start, end } : slot
}

export function contextRange(slot: Interval, duration: number) {
  return { start: Math.max(0, slot.start - 2), end: Math.min(duration, slot.end + 2) }
}

// The film is the master clock. Never stretch a different performance to fit.
export function candidateTime(slot: Interval, time: number) {
  return time >= slot.start && time < slot.end ? time - slot.start : null
}

export function clock(seconds: number) {
  const centiseconds = Math.round(seconds * 100)
  const part = (n: number) => String(n).padStart(2, '0')
  return part(Math.floor(centiseconds / 6000)) + ':' +
    part(Math.floor(centiseconds / 100) % 60) + '.' + part(centiseconds % 100)
}

export function syncFollower(video: HTMLVideoElement, offset: number | null, playing: boolean) {
  if (offset === null || !playing) video.pause()
  if (offset === null || !video.readyState) return
  // Seek exactly on pause and scrub. During playback, correct drift rather
  // than continually interrupting the decoder with tiny seeks.
  const tolerance = playing ? 0.045 : 0.0001
  if ((!playing || !video.seeking) && Math.abs(video.currentTime - offset) > tolerance) {
    video.currentTime = offset
  }
  if (playing && video.paused && !video.ended) return video.play()
}
