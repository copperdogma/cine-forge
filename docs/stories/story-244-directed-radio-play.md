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

Draft. Start with the comparison above. Set implementation boundaries and validation thresholds from evidence during build planning.

## Work Log

20270101-1055 — Captured the director's workflow against 199, 027. Story 199 proposes one audition sample. Sustained performances across an edited film remain untested. Next step is the Mariner comparison above.
