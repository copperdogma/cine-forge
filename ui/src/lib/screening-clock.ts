import type { Moment } from './directorial-intent'
import type { Note } from './screening'

type Sample = { at: number, seconds: number, visit: number, pin: Moment | null }

// The audio clock keeps advancing during pauses. Find the observed frame at
// utterance onset, not the playhead when the transcript comes back.
export class ScreeningClock {
  private samples: Sample[] = []
  private started = performance.now()
  private visit = 0
  private pin: Moment | null = null
  private version: number
  private limit: number
  constructor(version: number, limit: number) {
    this.version = version
    this.limit = limit
  }
  attach(video: HTMLVideoElement) {
    const sample = () => this.sample(video.currentTime)
    const seek = () => { this.visit++; sample() }
    const timer = window.setInterval(() => { if (!video.paused) sample() }, 100)
    const events = ['play', 'pause', 'ratechange', 'waiting', 'ended', 'seeked']
    sample()
    for (const name of events) video.addEventListener(name, sample)
    video.addEventListener('seeking', seek)
    return () => {
      clearInterval(timer)
      for (const name of events) video.removeEventListener(name, sample)
      video.removeEventListener('seeking', seek)
    }
  }
  sample(seconds: number) {
    this.samples.push({ at: performance.now(), seconds, visit: this.visit, pin: this.pin })
  }
  target(moment: Moment | null, seconds: number) {
    this.pin = moment
    this.sample(seconds)
  }
  range(seconds: number): Moment {
    const end = Math.min(this.limit, Math.max(0.5, seconds + 0.5))
    return { cut_version: this.version, start: Math.max(0, end - 2), end }
  }
  note(text: string, at: number, source: 'typed' | 'microphone'): Note {
    let index = this.samples.length - 1
    while (index >= 0 && this.samples[index].at > at) index--
    const sample = this.samples[index]
    // getRandomValues also works on HTTP previews where a microphone cannot be used.
    const id = Array.from(crypto.getRandomValues(new Uint8Array(16)),
      n => n.toString(16).padStart(2, '0')).join('')
    return {
      id, text, source, speaker: 'director',
      elapsed_ms: Math.max(0, Math.round(at - this.started)), visit: sample?.visit ?? 0,
      moment: sample?.pin ?? this.range(sample?.seconds ?? 0), needsTime: !sample,
    }
  }
}
