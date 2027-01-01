---
id: "243"
title: "Preserve Direction Across Renders"
status: "Done"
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
**Status**: Done
**Ideal Refs**: R7, R12, R14, R15, R17
**Spec Refs**: spec:7.1, spec:7.2, spec:4.10.7, spec:1.3, spec:6.3.4
**ADR Refs**: ADR-002, ADR-003
**Depends On**: 241, 166, 168

## Goal

Change the framing while preserving Rose’s glance. Keep the decisions and reusable production assets available when the prompt, blocking or generation model changes. A director can start with a single generated cut or choose to prepare assets first.

## Acceptance Criteria

- [x] Before generating, show requested changes, protected details, dependencies at risk and affected shots. Reuse unchanged voice, cast, prop, set, performance, blocking and camera references as available. No mandatory reconstruction of missing assets.
- [x] Compile per-target instructions from the same decisions. Show what the renderer actually received, what it cannot enforce and what remains unverified. A prompt mentioning a lock is insufficient proof.
- [x] Compare candidate and approved excerpt in sync. Demonstrate a shifted glance, missing glance and correct glance with changed framing. Distinguish preserving emotional intent from retaining exact footage. Require explicit resolution for incompatible locks and leave the accepted cut intact on failure or uncertainty.
- [x] Accept only the intended replacement, inspect continuity across neighboring cuts and restore the previous version. Promote a welcome accidental expression back into Story 241 with its evidence.

## Out of Scope

Guaranteeing pixel identity from generative models or imposing a universal asset preparation order.

## Eval Ladder Context

Reference conditioning alone does not demonstrate that a loved gesture survived a new take. No scored end-to-end result for this path yet. Use the Mariner elevator scene as the first rehearsal before claiming film-wide coverage.

## Approach Evaluation

Compare direct revision of the approved clip with explicit references on the same requested change. Check exact media reuse in code and test bounded visual judgments against director review. Score requested improvement and unintended changes separately, including cost. Repeat with a target lacking reference support.

## Architectural Fit

ADR-002 leaves the entry point optional. ADR-003 keeps direction upstream of compiled prompts. Neither specifies this feature's storage or interaction details.

## Files to Modify

- Reuse adapter contracts in `src/cine_forge/schemas/render.py` (340 lines). Keep revision-specific planning and delivery in the services listed below.
- Implemented in schemas/render_revision.py, api/routers/{intent_mood,render_revision}.py, services/{render_revision,revision_plan,revision_provider,revision_media,revision_assembly,decision_evidence,directorial_intent}.py, artifacts/edit_policy.py and modules/timeline/final_output_v1/{main,probe,selection}.py.
- Product surfaces in FinalOutputPlayer.tsx, components/revision/ and lib/render-revision.ts. Regression tests in test_render_revision.py, test_revision_provider.py, test_revision_assembly.py and render-revision.test.mjs.

## Redundancy / Removal Targets

Remove redundant prompt instructions when an adapter demonstrably carries the same decision directly.

## Tasks

- [x] Capture the acceptance example through the normal project pipeline. Compare the simplest baseline before choosing infrastructure.
- [x] Deliver the same operation headlessly and in the product. Inspect the resulting media or decisions and their lineage after reopening.
- [x] Verify desktop and mobile through the normal API with screenshots and clean consoles. Run affected schema, unit, lint, type and build checks.
- [x] Register any scored evaluation, classify mismatches and rerun the full example after changes.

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

Approved for synchronized desktop comparison and same-time switching on mobile. Story 166 selects recent available clips by default. Allowing an experiment into that track could change the next cut without a decision. Keep alternatives isolated, anchor reviews to immutable references and publish only on explicit acceptance. Story 168 supplies input usage and Story 241 supplies choices. ADR-002 supports starting from the cut or from a render. ADR-003 keeps intent upstream. This advances spec:7 climb and R13 without duplicating the notebook.

1. Establish controls using scene_004 of the Mariner elevator previs. Review the actual gesture first. Reframe the source locally, shift the timing, and omit the gesture in separate test examples. Preserve source media and timing provenance. Never represent these as generated takes or final footage. Use real driver-produced generated_video for final assembly checks. The parent final-render-provider-floor measures conditioning, with no paired gesture test. Defer film-wide scoring. Record cost, change achieved and collateral changes separately for direct reframing, reference-conditioned generation and a target without reference support. Register scored runs with evidence and classify mismatches. No new model selection. Use discovery before any new provider trial.
2. Define Pydantic schemas in new schemas/render_revision.py first. New services/render_revision.py and api/routers/render_revision.py expose plan, candidate, review, accept and restore headlessly via api/routers/intent_mood.py (329). Resolve exact cut, scene, clip, shot if known, neighbors, active notebook versions, change and risks. Require explicit conflict resolution. Keep missing assets optional. Reject stale bases and cross-project evidence. No new events or dependencies planned.
3. Reuse schemas/render.py (340), render_adapter_v1/unit_prompt.py (158), render_unit.py (170) and unit_artifacts.py (166). Compare planned inputs against the actual outgoing request, unsupported or prompt-only inputs and generated receipts. Reuse unchanged assets where supported. Keep trials off the selected track. Do not extend request_shaping.py (304, oversized function) or execution.py (190) unnecessarily. Current VideoGenerationRequest accepts stills and text. Direct local crop is the baseline. No claim of generative video editing where unsupported.
4. Extract clip selection from modules/timeline/final_output_v1/main.py (697) into a focused helper before changing it. Keep default assembly for ordinary renders. Allow a pinned ordered clip list and replace only the selected slot. Verify neighbors and duration, publish a new immutable cut, and restore via the same path. Test assembly failure, races, unknown evidence and conflict leave the prior cut selected. Keep original bytes for exact locks. Human review owns expression and timing. A bounded vision verdict could assist after calibration. Neither prose nor a model score establishes preservation.
5. Mount new ui/src/components/revision/ controls from FinalOutputPlayer.tsx (65), using new ui/src/lib/render-revision.ts and existing notebook and usage views. Avoid growing FinalOutputViewer.tsx (426). Recommend synced pictures on desktop, same-time switching on narrow screens. Offer loop, adjacent cuts, per-choice review, separate acceptance, restore and saving a discovery against the new evidence. No automatic acceptance or default verdict.
6. Add tests/unit/test_render_revision.py and ui/tests/render-revision.test.mjs. Exercise renderer, assembly, notebook, stale and unsupported inputs, failed writes, exact reuse and synced transport. Run affected unit suites, Ruff, UI lint, typecheck and build. Open real driver outputs through the API in Chromium at 1360 and 390 px, capture screens and console, reload and inspect selection and lineage. Use the manual UI walkthrough if automation is unavailable. Keep synthetic controls separate from acceptance. No unrelated provider or benchmark changes.

## Work Log

20270101-1055 — Captured the director's workflow against 241, 166, 168. Reference conditioning alone does not demonstrate that a loved gesture survived a new take. Next step is the Mariner comparison above.

20270101-1144 — Planning. All three dependencies Done. Ran make check-size. Oversized assembly and viewer addressed above. Inspected the eight-second the-mariner-64 scene_004 video at one-second intervals. Rose turns toward Mariner near the beginning. This project contains nine previs clips and no final output. Do not assume an approved performance or promote previs to final. Found newest-take selection in _generated_video_entries and no dedicated source-video field in VideoGenerationRequest. Prepared two local review mockups. Promoted to Pending for plan review. Next step after approval is to establish comparison controls and confirm candidate isolation before any paid render.

20270101 — Director approved synchronized desktop and switch-at-frame mobile. Starting control inspection and isolation checks.

20270101-1149 — Inspected the [Mariner controls](../research/story-243-glance.md). The 1.25× crop keeps the turn, a twelve-frame offset shifts it by 0.5 s, and a close-up removes it from view. These are eight-second deterministic previs controls. The explicit-reference route is blocked by the current transport. The text-only control uses an offline HTTP double. No model adoption, paid render, scored evaluation or registry change. Human judgment owns meaning. Byte identity, timing and permission are deterministic. No bounded or open-ended model is qualified to approve this performance.

20270101-1153 — Implemented typed planning and review, isolated candidate media, per-target instructions, original sound retention, explicit acceptance and immutable restore. Reused existing pack validation, prompt snapshots and request shaping instead of changing the main generation path. Extracted assembly selection and probes before adding reviewed selection support. Generic edits cannot rewrite accepted cuts or trial evidence. No new dependencies or events. Additional checks cover changed neighboring media and archived reviews. Reproduced an unresolved match after locking a preserved choice. Comparing the original choice and evidence across lock changes fixed it without transferring approval to revised intent.

20270101-1156 — Restarted API and Vite. Health 200. Used /api/projects/open on the original Story 194 driver-produced symbolic two-clip project. Chromium at 1360 and 390 px showed matching 1.76078 s paused playheads, one mobile picture, a working exact-footage block, neighbor playback, uncertain review without acceptance, and later explicit acceptance. Checked the expanded player after correcting its background. Reopened the accepted trial, switched at 1.25 s on mobile and verified the locked reference warning. No console, page or HTTP errors. Local screenshots under output/story243-evidence include wide.png, switch-original.png, switch-candidate.png, blocked.png and restored.png. These verify operator behavior. The symbolic test film does not measure performance quality.

Cut 4 replaces only scene_001_clip_001 with trial-9ddbc16b0bc74643a4b71595cf7cde57. The discovery references the replacement at 1.25–2.25 s. Clip 2 keeps its original reference. Cut 5 restores cut 3 with identical SHA-256 prefix 871e38acd1591c6a. The new cut and notebook evidence remain accessible. From Final Output open Try another take, choose a clip and check its plan. Headless callers use GET /api/projects/{project_id}/render-revisions?cut_version=N and POST /plan, /generate, /trials/{key}/review and /restore beneath the same route. Paid submissions require allow_provider.

20270101-1157 — Build handoff. 47 focused backend tests and six Node checks passed. Ruff, UI lint, tsc -b, production build and git diff checks passed with existing Vite chunk warning. Full make test-unit PYTHON=.venv/bin/python returned 2,555 passes and the same four pre-existing benchmark failures from Story 242. Reran focused tests after the lock fix. Remaining uncertainty covers provider performance and cross-device playback. Next step is independent validation.

20270101-1203 — Validated and closed, grade A for the scoped workflow. Independent in-session review found an unmatched discovery reaching unrelated slots, restoration dropping new locks, short picture masked by a longer audio stream and an invalid raw Edit affordance. Checked the actual Story 194 v5 second slot and reproduced the lock failure with the API. Reproduced 2 s picture hidden by 4 s audio. Two additional regressions showed restore accepted changed movie or source bytes. Fixed scope against the original evidence, required preserved locks and prior media hashes on restore, validated video duration before and after audio remux and extracted the raw editing check from ArtifactDetail.tsx. Older local trials without restore evidence cannot offer verified restore. Greenfield only.

Reran PYTHONPATH=src .venv/bin/python -m pytest on render_revision, revision_*, directorial_intent* and final_output* unit files (51 passed), six Node tests, Ruff, pnpm lint and pnpm build including tsc. Reused full baseline above on unrelated paths. Restarted API and Vite, reopened Story 194 via API. Confirmed the second clip excludes Silhouette and the raw edit button is absent. Clean browser checks at 1360 and 390 px, close-1360.png, close-390.png, close-plan.png and close-console.json in output/story243-evidence. ADR-002 and ADR-003 remain satisfied. No unresolved material findings for supported transports. Reference-conditioned generation remains unqualified, and no paid video request was issued.
