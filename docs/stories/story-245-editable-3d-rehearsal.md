---
id: "245"
title: "Editable 3D Rehearsal on the Film Timeline"
status: "Draft"
priority: "Medium"
ideal_refs:
  - "R4"
  - "R7"
  - "R8"
  - "R10"
  - "R15"
spec_refs:
  - "spec:6.1"
  - "spec:6.3"
  - "spec:10.1"
  - "spec:10.3"
  - "spec:5.4"
adr_refs:
  - "ADR-002"
  - "ADR-003"
depends_on:
  - "027"
  - "166"
category_refs:
  - "spec:6"
  - "spec:10"
  - "spec:5"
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

# Story 245 — Editable 3D Rehearsal on the Film Timeline

**Priority**: Medium
**Status**: Draft
**Ideal Refs**: R4, R7, R8, R10, R15
**Spec Refs**: spec:6.1, spec:6.3, spec:10.1, spec:10.3, spec:5.4
**ADR Refs**: ADR-002, ADR-003
**Depends On**: 027, 166

## Goal

Step from a shot into the same moment in an editable rehearsal. Direct by hand or conversation, then watch the consequences immediately. Enter from a script, timed audio or existing footage with a verified scene match.

## Acceptance Criteria

- [ ] Stage a simple elevator and hallway with functional doors, controls and oar. Give generic articulated actors distinct labels or colors and accurate height, reach and proportions. Preserve motion, contact, eyelines and camera paths across reopening.
- [ ] Scrub a timed shot, switch to rehearsal at the same beat, orbit without moving the shooting camera, move Rose or turn her head and replay the transition. Preserve audio and unrelated motion. Flag approximate or missing correspondence.
- [ ] Ask to reveal Rose’s face. If moving her breaks reach to the controls, explain with scene evidence and preview a camera shift and head turn. Let the director choose or override. Verify her hand still reaches and her face is visible.
- [ ] Shoot a second angle from the same action. Save revisions, compare with the old shot and undo. Pass only affected shots for optional regeneration under Story 243 or continue to Story 246.

## Out of Scope

A mandatory rehearsal stage, a custom general-purpose 3D editor or perfect reconstruction from arbitrary video.

## Eval Ladder Context

A playable previz clip alone cannot demonstrate repositioning a performer and reshooting the same action. No scored end-to-end result for this path yet. Use the Mariner elevator scene as the first rehearsal before claiming film-wide coverage.

## Approach Evaluation

Test direct scene editing with an existing 3D tool against an AI proposal applied to editable geometry. Measure reach, timing and camera visibility geometrically. Judge acting by watching both takes. Start with the button, then the oar and closing doors.

## Architectural Fit

ADR-002 leaves the entry point optional. ADR-003 keeps direction upstream of compiled prompts. Neither specifies this feature's storage or interaction details.

## Files to Modify

- Inspect `src/cine_forge/schemas/shot_plan.py` (85 lines) and timeline bindings. Plan focused scene and viewport components.
- Define any new cross-layer contracts in Pydantic first. Resolve exact service, API, UI and test files at build planning. Run `make check-size` before selecting owners and extract from oversized components before adding logic.

## Redundancy / Removal Targets

Keep one timed performance across camera angles. Retire redundant per-angle choreography if replay proves sufficient.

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

20270101-1055 — Captured the director's workflow against 027, 166. A playable previz clip alone cannot demonstrate repositioning a performer and reshooting the same action. Next step is the Mariner comparison above.
