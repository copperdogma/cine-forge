---
id: "242"
title: "Conversational Screenings with the AI Assistant Director"
status: "Draft"
priority: "Medium"
ideal_refs:
  - "R4"
  - "R5"
  - "R7"
  - "R10"
  - "R13"
  - "R14"
spec_refs:
  - "spec:5.4"
  - "spec:10.1"
  - "spec:10.3"
  - "spec:9.1"
  - "spec:4.5"
adr_refs:
  - "ADR-002"
  - "ADR-003"
depends_on:
  - "241"
  - "096"
  - "097"
  - "166"
category_refs:
  - "spec:5"
  - "spec:10"
  - "spec:9"
  - "spec:4"
compromise_refs:
  - "C5"
input_coverage_refs: []
architecture_domains:
  - "creative_direction_and_chat"
  - "api_service_and_operator_console"
roadmap_tags:
  - "directorial-intent"
legacy_system: ""
---

# Story 242 — Conversational Screenings with the AI Assistant Director

**Priority**: Medium
**Status**: Draft
**Ideal Refs**: R4, R5, R7, R10, R13, R14
**Spec Refs**: spec:5.4, spec:10.1, spec:10.3, spec:9.1, spec:4.5
**ADR Refs**: ADR-002, ADR-003
**Depends On**: 241, 096, 097, 166

## Goal

Watch a scene on repeat, record commentary over a whole cut without interruption, or talk and try changes as you go. Switch modes mid-screening without losing the thread. The assistant director can challenge a suggestion while leaving the director in charge.

## Acceptance Criteria

- [ ] Make recording opt-in with visible state, stop and discard controls for unsaved capture. Offer typed feedback without a microphone. Separate commentary from program sound and disclose what is retained before recording.
- [ ] During uninterrupted playback, collect positive, negative and uncertain reactions silently. Afterward present a review grouped by moment with replay, editable interpretations and deferred questions. Silence is not approval.
- [ ] Track media time independently of elapsed conversation time, including seeks, playback speed, repeats, delayed reactions and cut changes. Resolve “her” against actual footage where supported. When evidence is weak, offer neighboring moments or ask.
- [ ] Pause on Rose’s glance. Spend ten minutes discussing a different angle, a shorter pause and an unrelated later scene. Keep the glance anchored, attach the aside to its own target and return to the same frame. Keep the source cut when previewing alternatives.
- [ ] In live conversation, separate “keep the glance”, “try moving the camera”, “maybe shorten the pause” and a withdrawn idea. Review independently, preview a supported edit, accept or undo it and resume. Unavailable edits stay proposals. Never execute speculative discussion.

## Out of Scope

Always-on monitoring, inferring intent from unspoken reactions or requiring 3D to conduct a screening.

## Eval Ladder Context

Estimated scene durations alone cannot identify what was onscreen during a reaction. No scored end-to-end result for this path yet. Use the Mariner elevator scene as the first rehearsal before claiming film-wide coverage.

## Approach Evaluation

Compare a single transcript plus available footage with playback event anchors and replay evidence. Test a late comment across a cut, a seek and an ambiguous pronoun. Code owns clocks. Compare bounded candidate selection with open dialogue for ambiguous references. Judge attribution, missed praise, false commitments and interruption burden.

## Architectural Fit

ADR-002 leaves the entry point optional. ADR-003 keeps direction upstream of compiled prompts. Neither specifies this feature's storage or interaction details.

## Files to Modify

- Use `src/cine_forge/schemas/timeline.py` (36 lines) for scene identity. Keep session capture separate from `ui/src/components/FinalOutputViewer.tsx` (432 lines).
- Define any new cross-layer contracts in Pydantic first. Resolve exact service, API, UI and test files at build planning. Run `make check-size` before selecting owners and extract from oversized components before adding logic.

## Redundancy / Removal Targets

Reuse Chat About This, proposals and Story 241. Avoid a second assistant transcript or review inbox.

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

20270101-1055 — Captured the director's workflow against 241, 096, 097, 166. Estimated scene durations alone cannot identify what was onscreen during a reaction. Next step is the Mariner comparison above.
