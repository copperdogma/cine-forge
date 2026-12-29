import { test } from 'node:test'
import assert from 'node:assert/strict'
import { compositionInputs, studyDraft } from '../src/lib/design-study-draft.ts'

const round = {
  round_number: 2, model: 'gpt-image-1', count: 4, directive: 'Daylight',
  positive_refs: ['b', 'a'], negative_refs: ['c'], seed_image_filename: 'd',
}

test('reuse preserves ordered inputs and pins the historical seed across decisions', () => {
  const draft = studyDraft(round, true)
  draft.directive = 'Moonlight'
  const { inputs, errors } = compositionInputs(draft, 'new')
  assert.deepEqual(errors, [])
  assert.deepEqual(inputs, {
    directive: 'Moonlight', count: 4, model: 'gpt-image-1',
    positive_refs: ['b', 'a'], negative_refs: ['c'], seed_image_filename: 'd',
  })
  draft.positiveRefs.pop()
  assert.deepEqual(round.positive_refs, ['b', 'a'])
})

test('only fresh drafts follow latest, including after an empty historical seed', () => {
  assert.equal(compositionInputs(studyDraft(), 'new').seed, 'new')
  for (const draft of [studyDraft(round), studyDraft({ ...round, seed_image_filename: null }, true),
    studyDraft({ directive: 'legacy', count: 1, model: 'gpt-image-1' }, true)]) {
    assert.equal(compositionInputs(draft, 'new').seed, null)
  }
  assert.deepEqual(studyDraft(round).positiveRefs, [])
  assert.deepEqual(studyDraft(round).negativeRefs, [])
})

test('unavailable choices require replacement', () => {
  const draft = studyDraft({ ...round, count: 3, model: 'retired' }, true)
  assert.equal(compositionInputs(draft, null).errors.length, 2)
})

test('fresh drafts use Nano Banana while saved rounds retain their original model', () => {
  assert.equal(studyDraft().model, 'gemini-nano-banana-2.1')
  for (const model of ['gemini-nano-banana-2.1', 'imagen-4.0-generate-001', 'gpt-image-1']) {
    const { inputs, errors } = compositionInputs(studyDraft({ ...round, model }, true), null)
    assert.deepEqual(errors, [])
    assert.equal(inputs.model, model)
  }
})
