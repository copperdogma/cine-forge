---
id: "246"
title: "Finish an Animated Film in the Editable 3D Scene"
status: "Draft"
priority: "Medium"
ideal_refs:
  - "R7"
  - "R8"
  - "R9"
  - "R10"
  - "R14"
spec_refs:
  - "spec:6.3"
  - "spec:7.1"
  - "spec:7.2"
  - "spec:10.3"
adr_refs:
  - "ADR-002"
  - "ADR-003"
depends_on:
  - "245"
category_refs:
  - "spec:6"
  - "spec:7"
  - "spec:10"
compromise_refs:
  - "C6"
input_coverage_refs: []
architecture_domains:
  - "generation_and_visualization"
  - "api_service_and_operator_console"
roadmap_tags:
  - "performance-first"
legacy_system: ""
---

# Story 246 — Finish an Animated Film in the Editable 3D Scene

**Priority**: Medium
**Status**: Draft
**Ideal Refs**: R7, R8, R9, R10, R14
**Spec Refs**: spec:6.3, spec:7.1, spec:7.2, spec:10.3
**ADR Refs**: ADR-002, ADR-003
**Depends On**: 245

## Goal

Let an animated film grow out of the rehearsal itself. For the boy who escapes into imagined worlds, explore a restrained room and an expansive fantasy while keeping the child recognizable. Treat this contrast as a creative option.

## Acceptance Criteria

- [ ] Replace proxies progressively with finished rigs, sets, materials, lighting, effects and expressive facial animation. Preserve approved performance beats and cameras or show where proportions and contact need repair.
- [ ] Render and export a finished two-shot sequence with synchronized sound directly from the refined scene with generative video disabled. Inspect full-motion acting, lighting, continuity and transitions against director-approved style targets.
- [ ] Reopen the production, change one expression and render again. Verify unchanged shots, reusable assets, camera timing and restoration of the previous cut.
- [ ] Allow a selected shot to take a separate hybrid or generated route without losing the editable source or making that route a completion gate.

## Out of Scope

Building a renderer from scratch, mandating a particular aesthetic or claiming feature-length quality from two shots.

## Eval Ladder Context

A rehearsal proves staging only. Final-quality animation and export from the same scene need separate acceptance. No scored end-to-end result for this path yet. Use the Mariner elevator scene as the first rehearsal before claiming film-wide coverage.

## Approach Evaluation

Compare direct final rendering of the refined scene with a separate finishing pass only if needed. Check frame and sound alignment in code. Review the exported sequence at speed for emotional readability, deformation and flicker.

## Architectural Fit

ADR-002 leaves the entry point optional. ADR-003 keeps direction upstream of compiled prompts. Neither specifies this feature's storage or interaction details.

## Files to Modify

- Inspect `src/cine_forge/schemas/render.py` (340 lines), scene revisions from 245 and final assembly export.
- Define any new cross-layer contracts in Pydantic first. Resolve exact service, API, UI and test files at build planning. Run `make check-size` before selecting owners and extract from oversized components before adding logic.

## Redundancy / Removal Targets

Remove any readiness assumption that only generated video qualifies as final picture.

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

20270101-1055 — Captured the director's workflow against 245. A rehearsal proves staging only. Final-quality animation and export from the same scene need separate acceptance. Next step is the Mariner comparison above.
