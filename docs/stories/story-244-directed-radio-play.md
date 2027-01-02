---
id: "244"
title: "Direct a Radio Play from Cast Performances"
status: "Draft"
priority: "Medium"
ideal_refs:
  - "R4"
  - "R7"
  - "R8"
  - "R10"
spec_refs:
  - "spec:4.10.5"
  - "spec:4.10.6"
  - "spec:10.2"
  - "spec:10.3"
  - "spec:7.2"
adr_refs:
  - "ADR-002"
  - "ADR-003"
depends_on:
  - "199"
  - "027"
category_refs:
  - "spec:4"
  - "spec:10"
  - "spec:7"
compromise_refs:
  - "C5"
input_coverage_refs: []
architecture_domains:
  - "generation_and_visualization"
  - "api_service_and_operator_console"
roadmap_tags:
  - "performance-first"
legacy_system: ""
---

# Story 244 — Direct a Radio Play from Cast Performances

**Priority**: Medium
**Status**: Draft
**Ideal Refs**: R4, R7, R8, R10
**Spec Refs**: spec:4.10.5, spec:4.10.6, spec:10.2, spec:10.3, spec:7.2
**ADR Refs**: ADR-002, ADR-003
**Depends On**: 199, 027

## Goal

Listen to the whole film with eyes closed, then direct a single line in context. The audio production can stand alone or provide timing for rehearsal and picture.

[Story 247 — Interactive Table Read & Performance Capture](story-247-interactive-table-read-performance-capture.md) can supply selected human performances, cast-voice versions and cue timing for assembly here.

## Acceptance Criteria

- [ ] Carry selected voices across scenes. Play the complete script with separate speech, breaths, interruptions, silences, effects, ambience and optional music. Identify missing or temporary performances and preserve source rights and provenance.
- [ ] In the AirTag exchange, ask for more aggression from Mariner and irritation just under the surface from Rose. Compare takes in context, select independently and retain the other actor’s approved audio.
- [ ] Change a pause and hear the result. Show affected cues and picture timing before accepting, preserve unrelated takes and restore the earlier mix.
- [ ] Export a playable audio cut and timed tracks. Reopen at the same beat in any available picture representation.

## Out of Scope

Requiring picture generation, cloning voices or mastering a theatrical mix.

## Eval Ladder Context

Story 199 proposes one audition sample. Sustained performances across an edited film remain untested. No scored end-to-end result for this path yet. Use the Mariner elevator scene as the first rehearsal before claiming film-wide coverage.

## Approach Evaluation

Compare a single continuous read with separately directed takes. Listen for chemistry, stable voices, subtext and natural overlaps. Check script coverage, exact reuse and cue offsets in code before extending from two scenes to a whole script.

## Architectural Fit

ADR-002 leaves the entry point optional. ADR-003 keeps direction upstream of compiled prompts. Neither specifies this feature's storage or interaction details.

## Files to Modify

- Extend `src/cine_forge/schemas/track.py` (52 lines) and performance playback.
- Define any new cross-layer contracts in Pydantic first. Resolve exact service, API, UI and test files at build planning. Run `make check-size` before selecting owners and extract from oversized components before adding logic.

## Redundancy / Removal Targets

Use existing track manifests and casting references instead of parallel dialogue or audio timelines.

## Tasks

- [ ] Confirm the Story 199 casting handoff before generating performances. Validate the read against screenplay lines, speaker assignments and stage directions. Allow correction of uncertain cues without changing the screenplay.

- [ ] Capture the acceptance example through the normal project pipeline. Compare the simplest baseline before choosing infrastructure.
- [ ] Deliver the same operation headlessly and in the product. Inspect the resulting media or decisions and their lineage after reopening.
- [ ] Verify desktop and mobile through the normal API with screenshots and clean consoles. Run affected schema, unit, lint, type and build checks.
- [ ] Register any scored evaluation, classify mismatches and rerun the full example after changes.

## Workflow Gates

- [ ] Build complete: implementation finished, required checks run, and human summary shared
- [ ] Validation complete or explicitly skipped by user
- [ ] Story marked done via `/mark-story-done`

## Blocker Summary

N/A

## Blocker Evidence

N/A

## Unblock Condition

N/A

## Plan

Proposed for director review. Story 199 is still Draft. Its casting decision and a minimal audition implementation are the missing prerequisite. Recommended scope expansion (L) is to deliver 199’s audition and casting handoff first, then consume that same cast in 244. Keep the stories and evidence distinct. No cloning, video conditioning, replacement of the script parser or new production order. Do not begin provider submissions from a catalog check.

1. Story 199 first. Audition stock voices on the same short passage. Compare two pairings with Rose held fixed. Save immutable, independently selectable character voice references, provider identifiers and source permission records. Keep visual casting separate. Allow authorized recordings as takes without deriving a new voice. Restore an earlier cast without discarding later reads. Confirm the decision in spec:4.10.5 and 4.10.6. The Ideal already includes directing from auditions and switching to audio at a beat.
2. Check a continuous exchange against directed single-line takes on the same text and cast. Listen for speaker identity, aggression, restrained irritation, natural interruption and pronunciation. Track price and latency separately. Use approved isolated takes for line replacement. Use continuous audio as a listening control unless verified separable. Before any paid request show excerpt, provider, cost and whether audio or text will leave the project. A catalog listing establishes neither generation access nor quality.
3. Define Pydantic contracts first in new schemas/casting.py and schemas/radio_play.py. Use existing Timeline (schemas/timeline.py, 36 lines), TrackManifest (schemas/track.py, 52) and scene versions. Each utterance has source scene, element index, actor, original text and approved spoken text. Keep actions, parentheticals, breaths and explicit silence separate. Preserve both of Rose’s questions. Flag uncertain attributions for correction. Unreviewed script changes must not silently inherit approved performances. Code owns source coverage and cue timing. A bounded classifier could flag suspect elements after evaluation. A language model can propose alternatives but cannot settle an ambiguous speaker without review.
4. Add focused services/casting.py, radio_play.py, radio_mix.py and ai/speech.py with typed, headless API routes under api/routers/, mounted from intent_mood.py (331). Reuse injected assets for effects, room tone, authorized music and recordings. Keep the mix optional. Attach approved audio to dialogue_audio at presentation time and preserve it on rebuild. Before extending track_system_v1/main.py (600), extract existing audio-entry building into a focused helper. Do not grow services/injected_assets.py (811) or create another scene ordering. No new dependency expected beyond existing FFmpeg and provider transport.
5. Preview a replacement or pause delta with surrounding cues and picture impact. Never stretch approved audio or silently move picture. Keep source takes immutable. Publish a new mix only after confirmation, restore by reference and export a playable WAV, aligned stems and timed cue sheet with source references. Reopen at a mapped beat where evidence exists. Distinguish estimated timing from a verified match. Report temporary or missing cues throughout the project.
6. Proposed interface in new ui/src/pages/RadioPlay.tsx, components/radio-play/ and lib/radio-play.ts with entry in App.tsx (84) and ProjectHome.tsx (216). Prefer the script with inline timing adjustments and expandable track detail. Keep the current scene and line on narrow layouts. Leave CharacterPerformancePanel.tsx (437) and SceneWorkspacePage.tsx (1030) as upstream context. Alternatives rendered locally for review. Illustrative timing only.
7. Validate tests/unit/test_casting.py, test_radio_play.py, test_radio_mix.py, timeline/asset tests and ui/tests/radio-play.test.mjs. Require exact reuse of unaffected take bytes and correct cue shifts including overlaps. Reopen the Mariner project through the API, check two scenes before all 13, inspect export, compare at 1360 and 390 px with clean consoles and screenshots. Use the manual UI walkthrough if automation is unavailable. Run Ruff, unit, lint, types, build and methodology checks. Register any scored evaluation and classify mismatches. No film-wide capability claim from a sample.

## Work Log

20270101-1055 — Captured the director's workflow against 199, 027. Story 199 proposes one audition sample. Sustained performances across an edited film remain untested. Next step is the Mariner comparison above.

20270101-1206 — Exploration and plan. Story 027 provides optional picture media. Story 199 remains Draft with no voice selection artifact, audition endpoint or table-read generator. Its own dependencies 023, 029 and 097 are Done. ADR-002 supports optional entry. ADR-003 separates performance from persistent identity. No decision specifies casting storage. Checked spec:4, spec:7 and spec:10, the decision-model guidance, build map, Ideal and make check-size. The independent scene timeline and uploaded audio path are reusable. The existing dialogue contract handles shot prompts and cannot guarantee screenplay coverage.

Read-only baseline on the-mariner-64 through ArtifactStore and typed schemas. Timeline v6 has 13 scenes and track_manifest v7 has zero dialogue_audio entries. Scene 004 v2 labels element 15, “Mariner looks down and mumbles something.”, as dialogue after Rose. Shot plan v3 skips her first “What?” in this exchange. The complete text is present in canonical_script v1. Treat both as regression cases. No scored evaluation ran.

Ran discover-models --check-new against five configured providers. Its chat filters exclude speech. Read-only speech catalogs returned HTTP 200 for OpenAI and Google including gpt-4o-mini-tts and Gemini TTS entries. [Google speech documentation](https://ai.google.dev/gemini-api/docs/speech-generation) describes both single and multiple speakers. That supports a paired baseline. The existing CineForge video transport accepts no voice file. No speech was generated, no screenplay was uploaded and no model was adopted. Keep Draft until the casting prerequisite and sequencing are approved. The next check is a real audition comparison and consent/provenance handoff in Story 199.

20270101-1228 — Story 199 now owns the independent audio-understanding pilot. The voice-only and engineering controls test isolated words, actor changes and a gap between two utterances. They cannot qualify a full read. Before finishing 244, test actual scenes for speaker attribution, unwanted overlap, timing changes, exact words and preservation of adjacent approved performances. A failure must leave the prior approved mix untouched. Do not route private production dialogue to a second provider via an existing generation permission.

20270101-1234 — [Attempt 072](../evals/attempts/072-native-listening.md) demonstrates why picture timing must be checked independently. A single directed line stretched from 2.61 to 4.20 seconds, and two listeners accepted a pitch overshoot. Keep story open. Test retakes against the original cues, approved partner audio and actual scene evidence.

20270101-1414 — The [director audition panel](../evals/attempts/073-audition-calibration.md) now records first impressions separately from critiques and final calls. Use the same distinction when validating real scenes with overlapping voices. The artificial pause controls are insufficient to qualify timing judgments in a full read.
