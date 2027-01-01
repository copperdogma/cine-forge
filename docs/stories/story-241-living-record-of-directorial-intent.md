---
id: "241"
title: "Living Record of Directorial Intent"
status: "Draft"
priority: "Medium"
ideal_refs:
  - "R4"
  - "R7"
  - "R12"
  - "R13"
  - "R14"
  - "R15"
spec_refs:
  - "spec:9.1"
  - "spec:9.3"
  - "spec:4.5"
  - "spec:4.10.7"
  - "spec:1.3"
  - "spec:5.4"
  - "spec:7.2"
adr_refs:
  - "ADR-002"
  - "ADR-003"
depends_on:
  - "017"
  - "033"
  - "131"
  - "141"
category_refs:
  - "spec:9"
  - "spec:4"
  - "spec:1"
  - "spec:5"
  - "spec:7"
compromise_refs:
  - "C7"
input_coverage_refs: []
architecture_domains:
  - "creative_direction_and_chat"
  - "api_service_and_operator_console"
roadmap_tags:
  - "directorial-intent"
legacy_system: ""
---

# Story 241 — Living Record of Directorial Intent

**Priority**: Medium
**Status**: Draft
**Ideal Refs**: R4, R7, R12, R13, R14, R15
**Spec Refs**: spec:9.1, spec:9.3, spec:4.5, spec:4.10.7, spec:1.3, spec:5.4, spec:7.2
**ADR Refs**: ADR-002, ADR-003
**Depends On**: 017, 033, 131, 141

## Goal

“Keep the way Rose looks at him. The pause afterward can go.” Let a director save that distinction, find it from the shot or the project brief and revise it later. A discovery in a finished render is as legitimate as a choice made before shooting.

Start with manual selection on an existing cut. [Screenings](story-242-conversational-screenings.md) can propose the same decisions and [rendering](story-243-preserve-direction-across-renders.md) consumes them. Neither is required to remember a choice.

## Acceptance Criteria

- [ ] Separate the intention (irritation with affection underneath) from its realization (this glance). Save the exact replayable excerpt or immutable media reference and range, cut version, subject, scope, speaker, source turn, reason and alternatives. Support a project-wide choice with no time range.
- [ ] Distinguish unspecified (free), preferred (soft guidance), approved (retain by default), cherished (flag risk prominently), locked (explicit release required) and rejected (avoid that alternative within scope). A cherished glance can be recreated unless the director protects that exact take.
- [ ] Keep importance, confidence and permission distinct. Praise can propose a choice. Only an authorized explicit action locks or unlocks one. Honor existing asset locks independently.
- [ ] Show what applies here and why, including conflicts between broad direction and local exceptions. Let the director correct, supersede, undo or branch a choice without erasing the original. Never generalize this glance into a blanket taste rule.
- [ ] Reopen after a recut. Follow the same performance to its new position or mark it unresolved if removed or ambiguous. Replaying the original evidence still works. A rejected take stays rejected only in the intended context.

## Out of Scope

Recording sessions, generation enforcement and replacing the existing preference system.

## Eval Ladder Context

Decision records carry rationale and artifact references, but lack moment-level evidence and strength. No scored end-to-end result for this path yet. Use the Mariner elevator scene as the first rehearsal before claiming film-wide coverage.

## Approach Evaluation

Compare retrieving the original transcript and brief in one call with direct lookup of a scoped decision. Ask what can change after a recut and a contradictory later note. Code resolves identities and permissions. Compare a bounded classifier for scope with open reasoning for nuance. Require the correct excerpt, current decision and explanation.

## Architectural Fit

ADR-002 leaves the entry point optional. ADR-003 keeps direction upstream of compiled prompts. Neither specifies this feature's storage or interaction details.

## Files to Modify

- Extend the decision and creative brief flows around `src/cine_forge/schemas/suggestion.py` (54 lines).
- Define any new cross-layer contracts in Pydantic first. Resolve exact service, API, UI and test files at build planning. Run `make check-size` before selecting owners and extract from oversized components before adding logic.

## Redundancy / Removal Targets

Extend Decision and the transparent brief. Avoid a second project memory or a separate approval system.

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

20270101-1055 — Captured the director's workflow against 017, 033, 131, 141. Decision records carry rationale and artifact references, but lack moment-level evidence and strength. Next step is the Mariner comparison above.
