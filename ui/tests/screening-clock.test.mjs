import { test } from 'node:test'
import assert from 'node:assert/strict'
import { ScreeningClock } from '../src/lib/screening-clock.ts'

test('speech returns to the frame and visit at onset even after seeking away and back', t => {
  let now = 100
  t.mock.method(performance, 'now', () => now)
  const clock = new ScreeningClock(3, 8)
  const video = Object.assign(new EventTarget(), {currentTime: 2.25, paused: true})
  globalThis.window = globalThis
  const detach = clock.attach(video)
  try {
    now += 600000
    const paused = clock.note('Keep her glance', now, 'typed')
    assert.equal(paused.elapsed_ms, 600000)
    now++
    video.currentTime = 6
    video.dispatchEvent(new Event('seeking'))
    assert.equal(clock.note('Aside', now, 'typed').moment.start, 4.5)
    now++
    video.currentTime = 2.25
    video.dispatchEvent(new Event('seeking'))
    const delayed = clock.note('Hello', 101, 'microphone')
    assert.deepEqual(delayed.moment, paused.moment)
    assert.equal(delayed.visit, 0)
    assert.equal(clock.note('Again', now, 'typed').visit, 2)
  } finally {
    detach()
    delete globalThis.window
  }
})

test('an explicit discussion target survives playback and only affects subsequent remarks', t => {
  let now = 0
  t.mock.method(performance, 'now', () => now)
  const clock = new ScreeningClock(7, 8)
  clock.sample(0)
  const pin = {cut_version:7, start:2, end:3}
  now++
  clock.target(pin, 5)
  now++
  clock.sample(6)
  assert.deepEqual(clock.note('This', now, 'typed').moment, pin)
  assert.equal(clock.note('Earlier', 0, 'microphone').moment.start, 0)
  now++
  clock.target(null, 8.046)
  assert.equal(clock.note('End', now, 'typed').moment.end, 8)
  assert.equal(clock.note('Unplaced', -1, 'microphone').needsTime, true)
})
