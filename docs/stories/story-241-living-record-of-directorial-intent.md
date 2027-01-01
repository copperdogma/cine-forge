---
id: "241"
title: "Living Record of Directorial Intent"
status: "Done"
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
**Status**: Done
**Ideal Refs**: R4, R7, R12, R13, R14, R15
**Spec Refs**: spec:9.1, spec:9.3, spec:4.5, spec:4.10.7, spec:1.3, spec:5.4, spec:7.2
**ADR Refs**: ADR-002, ADR-003
**Depends On**: 017, 033, 131, 141

## Goal

“Keep the way Rose looks at him. The pause afterward can go.” Let a director save that distinction, find it from the shot or the project brief and revise it later. A discovery in a finished render is as legitimate as a choice made before shooting.

Start with manual selection on an existing cut. [Screenings](story-242-conversational-screenings.md) can propose the same decisions and [rendering](story-243-preserve-direction-across-renders.md) consumes them. Neither is required to remember a choice.

## Acceptance Criteria

- [x] Separate the intention (irritation with affection underneath) from its realization (this glance). Save the exact replayable excerpt or immutable media reference and range, cut version, subject, scope, speaker, source turn, reason and alternatives. Support a project-wide choice with no time range.
- [x] Distinguish unspecified (free), preferred (soft guidance), approved (retain by default), cherished (flag risk prominently), locked (explicit release required) and rejected (avoid that alternative within scope). A cherished glance can be recreated unless the director protects that exact take.
- [x] Keep importance, confidence and permission distinct. Praise can propose a choice. Only an authorized explicit action locks or unlocks one. Honor existing asset locks independently.
- [x] Show what applies here and why, including conflicts between broad direction and local exceptions. Let the director correct, supersede, undo or branch a choice without erasing the original. Never generalize this glance into a blanket taste rule.
- [x] Reopen after a recut. Follow the same performance to its new position or mark it unresolved if removed or ambiguous. Replaying the original evidence still works. A rejected take stays rejected only in the intended context.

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

- [x] Capture the acceptance example through the normal project pipeline. Compare the simplest baseline before choosing infrastructure.
- [x] Deliver the same operation headlessly and in the product. Inspect the resulting media or decisions and their lineage after reopening.
- [x] Verify desktop and mobile through the normal API with screenshots and clean consoles. Run affected schema, unit, lint, type and build checks.
- [x] Rechecked the full example after changes. No AI module, model or scored eval was run.

## Workflow Gates

- [x] Build complete: implementation finished, required checks run, and human summary shared
- [x] Validation complete or explicitly skipped by user
- [x] Story marked done via `/mark-story-done`

## Blocker Summary

N/A

## Blocker Evidence

N/A

## Unblock Condition

N/A

## Plan

Approved and implemented. Keep the existing roadmap focus. R13 and R14 require durable decisions even when C7 working memory goes away. ADR-002 allows entry from the cut or brief. ADR-003 keeps choices upstream. Spec 9.1 and 9.3 make the immutable record authoritative. The user selects the subject, range and importance here. Neither retrieval from prose nor a classifier can confer permission or establish exact media identity. Inferred suggestions belong to 242 and enforcement in generation to 243.

1. **Contract and regression tests.** In `src/cine_forge/schemas/suggestion.py` (54 lines) extend Decision with optional typed directorial detail. New `schemas/directorial_intent.py` defines scope, evidence, disposition, authority, revision and read/write contracts. Preserve ordinary suggestion and impact decisions. Cover missing evidence, bounds, untrusted speaker identity and stale revisions in new `tests/unit/test_directorial_intent.py`.
2. **Store and resolve.** New `src/cine_forge/services/directorial_intent.py` uses ArtifactStore decision versions with source refs and expected head checks. Undo appends a revision. Branch gets a new identity linked to the source, inactive until chosen. Separate exact-take protection from the idea and require explicit human release before changing a lock. Surface overlapping local and project choices together with reasons and explicit exceptions. Keep rejected variants scoped. Do not train global taste from a local note.
3. **Playback evidence.** New sibling `decision_evidence.py` derives clip-local intervals from the selected final_output version and included clips. Preserve original replay through immutable references. Resolve each span only by unique generated-video identity and supported timing in the new cut. Repeated, missing or incompatible spans need review. Test reordered, removed, repeated and boundary-crossing intervals, using real output timings. Avoid estimating from script duration.
4. **Headless access.** Mount a focused new `api/routers/directorial_intent.py` under `api/routers/intent_mood.py` (321 lines) using the existing project store and access checks. Typed project decision list/detail, create, revise, branch, restore and explicit lock actions. Derive actor from the trusted operator context. Reject foreign media, stale writes and attempts to override asset locks. Exercise via new `tests/unit/test_directorial_intent_api.py`. No changes to app.py (755) or new packages planned.
5. **Interface choice.** Recommend inline range capture under the player plus a searchable review list beside the project brief. Alternative opens the same editor from a notebook with replay. New `ui/src/components/intent/DirectorChoices.tsx`, `MomentEditor.tsx` and `ui/src/lib/directorial-intent.ts` share queries and mutations. Extract player from FinalOutputViewer.tsx (432) and viewer dispatch from pages/ArtifactDetail.tsx (648) before passing the viewed version. Extract the brief section from pages/IntentMoodPage.tsx (622) before mounting choices. Leave the shared read-only prompt preview unchanged. Decompose oversized functions first. All new files start at zero lines.
6. **Verify.** Reopen from both surfaces, compare original evidence with recut, review conflicts, undo, branch and release locks. Check suggestion, memory, preference, creative brief and cut regressions, backend unit and Ruff, UI lint/type/build and methodology. Use Playwright desktop and mobile screenshots and console on a real driver-produced cut, following docs/runbooks/browser-automation-and-mcp.md if blocked. Use Mariner for the intended scenario and document any substitute footage. Approval covers new schema, API and UI choice only.

## Work Log

20270101-1055 — Captured the director's workflow against 017, 033, 131, 141. Decision records carry rationale and artifact references, but lack moment-level evidence and strength. Next step is the Mariner comparison above.


20270101-1105 — Exploration for build. The unmodified Decision model dropped all three probe fields (scope, strength, time_range). Inspected Story 194 output v3, where a clip spans output seconds 0–4 but scene seconds 0–7. Use output offsets. Checked Stories 017, 033, 131, 141, ADRs 002/003, design principles, memory_support and suggestion/impact writers. Keep one decision history. Size check flagged the viewer and page owners above. Pending plan approval before implementation.

20270101-1110 — Both interfaces approved. Promoted through Pending to In Progress. Added typed contracts first. Include the generic edit path in api/artifact_editing.py (392 lines) so raw edits cannot bypass operator actions. Keep inactive branches out of active memory summaries in services/memory_support.py (409). Verify normal playback using the existing Story 194 driver project in isolation.

20270101-1113 — Implemented the project operator routes at GET/POST `/api/projects/{project_id}/directorial-intent` and GET/POST `/{choice_id}` beneath that collection for history and revisions. Store immutable Decision versions with original cut, clip-local ranges and source notes. Requiring a matching head prevents silent overwrites. Locks require explicit release, including before restore. This uses the existing trusted operator boundary, without new user identity or automated interpretation. Scoped memory summaries retain rejection and range. Inactive alternatives stay out of active memory. Overlap review uses the same case-insensitive subject and intersecting scopes. It does not infer semantic contradiction.

20270101-1115 — Added inline capture, a playhead filter and searchable notebook. Extracted ArtifactContent, ArtifactMetadataCard, FinalOutputPlayer, IntentBreakdownGate, IntentBriefSection and PropagatedGroupCard. Shared ChoiceEntry, MomentEditor and DirectorChoices keep replay and history in sync. Existing player, brief and decision storage remain the only owners. No duplicate memory, prompt changes, new provider, permissions or dependency. First desktop playback overshot by about 0.25 seconds. [Timing investigation](../research/story-241-excerpt-playback.md) documents the correction and its limits.

20270101-1116 — Verified through the normal API after restarting the backend. GET /api/health returned 200 with status ok. Opened the original driver-created test project story-194-ui-check-88201 through /api/projects/open for acceptance. Earlier isolated copy was mechanical smoke only. Used /artifacts/final_output/project/3 and /intent under that project. Its two-clip confession sequence stood in for Mariner, whose elevator recut cases are mechanical API fixtures. No claim about model understanding or performance quality. Playwright Chromium at 1360×950 and 390×844 recorded no console warnings/errors, failed HTTP statuses or page errors. Local screenshots in output/story241-evidence include choice.png, notebook.png, mobile-editor.png and mobile-notebook.png. Reviewed saved metadata and source spans, replay, lock and release, edit, history, restore, branch, scope overlap, playhead filtering, search across navigation and original replay at 2.25s and 5.75s. Browser verification used desktop Chrome emulation for the narrow viewport.

20270101-1117 — 85 focused unit tests passed, including 15 direction tests and concurrent edit protection. Backend Ruff, UI lint, TypeScript, production build and diff checks passed. Vite reports a large chunk. Full unit run during implementation returned 2,493 passes and four failures. Reran those same four against unchanged e25b613, all reproduced. Two final render contract tests fail on JPEG bytes and Anthropic method length, GPT-6.1 verification fails on frozen provider bytes and the video dataset test fails on registry quarantine. No benchmark changes. Next step is independent validation before closure. Stories 242 and 243 own recorded screenings and generation enforcement.

20270101-1120 — Validation and closure. Independent in-session UI review found simultaneous playback, a last-frame selection beyond actual clip coverage, and possible loss of a new form during an outstanding save. Reproduced the first two on the original Story 194 v3 film. Pause the cut for current and historical replays, bound selections to both media and clip ends, and disable new forms during saves. Rechecked wiring after restarting Vite. At 1360 and 390 pixels the main player stayed paused at the original position. Saved 7.5–8.0s despite 8.04644s container duration. No page, console or HTTP errors. See local review-replay-1360.png, review-replay-390.png and review-tail.png in output/story241-evidence.

- [x] Validation grade A for the scoped path. No remaining material findings. Reran PYTHONPATH=src .venv/bin/python -m pytest on the nine affected unit files (85 passed), Ruff on src/tests, UI lint, tsc -b and production build. Reused unchanged backend full-suite comparison against e25b613 above. Four unrelated failures persist. Used independent in-session review instead of opening a separate Codex review session.
- [x] Tenets and docs checked. Immutable evidence, typed contracts, reuse of decision memory and the player, and explicit operator control fit ADR-002/003. No new architecture drift or redundant workflow identified. CalVer and planning outputs refreshed. No scored eval. Dependencies met. Close now. Separate screening and render work remains in 242 and 243.
