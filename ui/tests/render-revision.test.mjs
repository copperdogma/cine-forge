import assert from 'node:assert/strict'
import { test } from 'node:test'
import { candidateTime, clock, contextRange, focusRange, syncFollower } from '../src/components/revision/comparison.ts'

const slot = { start: 12, end: 20 }

test('replay uses absolute times while candidate offsets stay clip-local', () => {
  assert.equal(candidateTime(slot, 11.99), null)
  assert.equal(candidateTime(slot, 12), 0)
  assert.equal(candidateTime(slot, 13.25), 1.25)
  assert.equal(candidateTime(slot, 20), null)
  assert.equal(candidateTime(slot, 21), null)
})

test('loop only the portion of the protected gesture in this clip', () => {
  assert.deepEqual(focusRange(slot, {start: 11, end: 13.2}), {start: 12, end: 13.2})
  assert.deepEqual(focusRange(slot, {start: 19, end: 21}), {start: 19, end: 20})
  assert.deepEqual(focusRange(slot, {start: 21, end: 25}), slot)
  assert.deepEqual(focusRange(slot), slot)
})

test('continuity preview stays inside the available film', () => {
  assert.deepEqual(contextRange(slot, 22.1), {start: 10, end: 22})
  assert.deepEqual(contextRange({start: 1, end: 9}, 9.5), {start: 0, end: 9.5})
  assert.equal(clock(59.999), '01:00.00')
})

test('follow playback, correct drift, seek on pause, and silence adjacent footage', () => {
  const follower = {
    readyState: 4, paused: true, currentTime: 0, seeking: false, ended: false,
    pause() {this.paused = true},
    play() {this.paused = false},
  }
  syncFollower(follower, 1.5, true)
  assert.equal(follower.paused, false)
  assert.equal(follower.currentTime, 1.5)
  syncFollower(follower, 1.51, true)
  assert.equal(follower.currentTime, 1.5)
  syncFollower(follower, 2, true)
  assert.equal(follower.currentTime, 2)
  syncFollower(follower, 2.01, false)
  assert.equal(follower.paused, true)
  assert.equal(follower.currentTime, 2.01)
  syncFollower(follower, 3, true)
  syncFollower(follower, null, true)
  assert.equal(follower.paused, true)
})
