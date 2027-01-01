/** Each clip is a complete file. MediaRecorder timeslice blobs may lack container headers. */
export interface Clip {
  blob: Blob
  at: number
}

export function closeMic(stream: MediaStream) {
  for (const track of stream.getTracks()) track.stop()
}

export function micType() {
  return typeof MediaRecorder === 'undefined'
    ? undefined
    : ['audio/webm;codecs=opus', 'audio/mp4'].find(type => MediaRecorder.isTypeSupported(type))
}

// A local amplitude detector chooses convenient file boundaries. It never interprets a remark.
function pauseDetector(stream: MediaStream) {
  const context = new AudioContext()
  const analyser = context.createAnalyser()
  analyser.fftSize = 2048
  context.createMediaStreamSource(stream).connect(analyser)
  const signal = new Float32Array(analyser.fftSize)
  return {
    audible() {
      if (context.state !== 'running') return undefined
      analyser.getFloatTimeDomainData(signal)
      let sum = 0
      for (const sample of signal) sum += sample * sample
      return sum / signal.length > 0.000064
    },
    close: () => void context.close(),
  }
}

export function recordMic(
  stream: MediaStream,
  mimeType: string,
  receive: (clip: Clip) => void,
  finished: (error?: string) => void,
) {
  let meter: ReturnType<typeof pauseDetector> | undefined
  try {
    meter = pauseDetector(stream)
  } catch {
    // Segment using bounded files on devices without microphone metering.
  }
  let recording = true
  let discard = false
  let timer: number | undefined
  let failure: string | undefined
  let recorder: MediaRecorder

  function stop(drop = false, error?: string) {
    discard ||= drop
    if (!recording) return
    recording = false
    failure = error
    clearInterval(timer)
    if (recorder?.state === 'recording') recorder.stop()
    closeMic(stream)
    meter?.close()
  }

  function capture() {
    const next = new MediaRecorder(stream, { mimeType, audioBitsPerSecond: 64000 })
    recorder = next
    const at = performance.now()
    const pieces: Blob[] = []
    let lastSound = 0
    let onset = 0
    let metered = false
    next.ondataavailable = e => { if (e.data.size) pieces.push(e.data) }
    next.onerror = () => stop(false, 'Recording failed. Check the microphone or type a note.')
    next.onstop = () => {
      clearInterval(timer)
      if (!discard && pieces.length && (!metered || lastSound)) {
        receive({ at: onset || -1, blob: new Blob(pieces, { type: mimeType }) })
      }
      if (recording && stream.active) {
        start()
      } else {
        stop(false, 'Microphone disconnected.')
        finished(failure)
      }
    }
    next.start()
    timer = window.setInterval(() => {
      if (next.state !== 'recording') return
      const now = performance.now()
      const audible = meter?.audible()
      if (audible !== undefined) metered = true
      if (audible) {
        if (!onset) onset = now
        lastSound = now
      }
      const quiet = lastSound > 0 && now - lastSound > 850
      const limit = metered && !onset ? 5000 : 20000
      if (quiet || now - at >= limit) next.stop()
    }, 40)
  }

  function start() {
    try {
      capture()
    } catch {
      stop()
      finished('This device could not start recording. You can still type a note.')
    }
  }
  stream.getAudioTracks()[0].onended = () => stop(false, 'Microphone disconnected.')
  start()
  return stop
}
