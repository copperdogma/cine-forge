---
id: "243"
title: "Preserve Direction Across Renders"
status: "Draft"
priority: "Medium"
ideal_refs:
  - "R7"
  - "R12"
  - "R14"
  - "R15"
  - "R17"
spec_refs:
  - "spec:7.1"
  - "spec:7.2"
  - "spec:4.10.7"
  - "spec:1.3"
  - "spec:6.3.4"
adr_refs:
  - "ADR-002"
  - "ADR-003"
depends_on:
  - "241"
  - "166"
  - "168"
category_refs:
  - "spec:7"
  - "spec:4"
  - "spec:1"
  - "spec:6"
compromise_refs:
  - "C5"
  - "C6"
input_coverage_refs: []
architecture_domains:
  - "generation_and_visualization"
  - "api_service_and_operator_console"
roadmap_tags:
  - "directorial-intent"
legacy_system: ""
---

# Story 243 — Preserve Direction Across Renders

**Priority**: Medium
**Status**: Draft
**Ideal Refs**: R7, R12, R14, R15, R17
**Spec Refs**: spec:7.1, spec:7.2, spec:4.10.7, spec:1.3, spec:6.3.4
**ADR Refs**: ADR-002, ADR-003
**Depends On**: 241, 166, 168

## Goal

Change the framing while preserving Rose’s glance. Keep the decisions and reusable production assets available when the prompt, blocking or generation model changes. A director can start with a single generated cut or choose to prepare assets first.

## Acceptance Criteria

- [ ] Before generating, show requested changes, protected details, dependencies at risk and affected shots. Reuse unchanged voice, cast, prop, set, performance, blocking and camera references as available. No mandatory reconstruction of missing assets.
- [ ] Compile per-target instructions from the same decisions. Show what the renderer actually received, what it cannot enforce and what remains unverified. A prompt mentioning a lock is insufficient proof.
- [ ] Compare candidate and approved excerpt in sync. Demonstrate a shifted glance, missing glance and correct glance with changed framing. Distinguish preserving emotional intent from retaining exact footage. Require explicit resolution for incompatible locks and leave the accepted cut intact on failure or uncertainty.
- [ ] Accept only the intended replacement, inspect continuity across neighboring cuts and restore the previous version. Promote a welcome accidental expression back into Story 241 with its evidence.

## Out of Scope

Guaranteeing pixel identity from generative models or imposing a universal asset preparation order.

## Eval Ladder Context

Reference conditioning alone does not demonstrate that a loved gesture survived a new take. No scored end-to-end result for this path yet. Use the Mariner elevator scene as the first rehearsal before claiming film-wide coverage.

## Approach Evaluation

Compare direct revision of the approved clip with explicit references on the same requested change. Check exact media reuse in code and test bounded visual judgments against director review. Score requested improvement and unintended changes separately, including cost. Repeat with a target lacking reference support.

## Architectural Fit

ADR-002 leaves the entry point optional. ADR-003 keeps direction upstream of compiled prompts. Neither specifies this feature's storage or interaction details.

## Files to Modify

- Review adapter inputs in `src/cine_forge/schemas/render.py` (340 lines) and the compiled prompt and take comparison surfaces.
- Define any new cross-layer contracts in Pydantic first. Resolve exact service, API, UI and test files at build planning. Run `make check-size` before selecting owners and extract from oversized components before adding logic.

## Redundancy / Removal Targets

Remove redundant prompt instructions when an adapter demonstrably carries the same decision directly.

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

20270101-1055 — Captured the director's workflow against 241, 166, 168. Reference conditioning alone does not demonstrate that a loved gesture survived a new take. Next step is the Mariner comparison above.
