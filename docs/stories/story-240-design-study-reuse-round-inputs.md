---
id: "240"
title: "Reuse and Edit Design Study Round Inputs"
status: "Done"
priority: "Medium"
ideal_refs:
  - "R7 (generate -> react -> refine)"
  - "R12 (transparency & control)"
spec_refs:
  - "spec:5.4"
  - "spec:4.10.2"
adr_refs:
  - "ADR-002"
depends_on:
  - "121"
category_refs:
  - "spec:5"
  - "spec:4"
compromise_refs: []
input_coverage_refs: []
architecture_domains: []
roadmap_tags: []
legacy_system: ""
---

# Story 240 — Reuse and Edit Design Study Round Inputs

**Priority**: Medium
**Status**: Done
**Ideal Refs**: R7, R12
**Spec Refs**: spec:5.4, spec:4.10.2
**ADR Refs**: ADR-002
**Depends On**: 121

## Goal

Let a director revisit an older character study, change only the lighting instruction and see exactly which choices will carry forward. Story 121 intentionally leaves out session references when branching from a directive. Preserve that shortcut and add an explicit way to reuse the saved composition. The new contract covers historical input identity through submission, beyond the original directive shortcut.

## Eval Ladder Context

This is an interaction and data integrity change. The parent check is the Design Study contact sheet through a new round. Compare the saved fields, draft, submitted request and persisted result. A visual quality benchmark cannot establish which inputs survived.

## Acceptance Criteria

- [x] Clearly distinguish reusing the directive alone (existing branch behavior with references cleared and seed off) from reusing the round inputs. Neither action generates or silently overwrites unsaved edits. Cancel keeps the current draft intact.
- [x] Full reuse opens an editable draft showing source round, directive, model, count, positive and negative thumbnails and historical seed. Preserve ordering, polarity and explicit absence. A newer seed decision never replaces the original. The director can edit or remove inputs and start fresh.
- [x] With two rounds and distinct seeds, edit only the older directive and press Generate once. Verify one request and one new round with the edited text and otherwise identical supported fields. Reopening the project preserves the originals, favorites and decisions. Switching entities cannot carry the draft across.
- [x] For unavailable files, models or unsupported counts, identify the problem before generation and require explicit removal or replacement. Cover legacy empty fields and a reference that disappears after loading. No silent fallback or paid call on invalid inputs.
- [x] Explain that current context and preferences may change the prompt. Distinguish prompt guidance from actual image conditioning. Verify the provider boundary with a stub. The current compiler adds generic variation language for a seed and the route passes a prompt to generate_image. Never imply exact visual reproduction or that a provider saw a saved image merely because its filename was recorded.

## Out of Scope

New provider conditioning, pixel replay, freezing compiled prompts, cost estimates (Story 138), Fil dependencies, new workspaces and changing project priorities.

## Approach Evaluation

- **Simplification baseline / AI-only** — A single call cannot own draft state or verify local file availability. Compare exact field equality against the existing shortcut first. No model inference is required for copying identifiers.
- **Hybrid** — Assess whether explanatory text needs inference given the known source fields and provider limitations. Reject extra latency without measured benefit.
- **Pure code** — Compare a shared draft initializer with extending current component state. Choose at build time using the two-round test, cancel behavior and handling of unavailable inputs.
- **Constraints** — ADR-002 favors working in place. Both categories are on hold. Keep this a bounded interaction correction in the existing workspace without changing campaign focus.

## Tasks

- [x] Capture the current shortcut behavior. Trace saved filenames through resolution, compiler, request, provider stub and persisted round. Include a null seed and later seed decision.
- [x] Implement both explicit actions with shared draft handling, edit protection, source previews and reset. Validate within the same project and entity before submission and again server-side before recording or spending.
- [x] Add focused UI and API regressions for every acceptance case. Verify desktop and mobile via normally created project rounds, including keyboard and touch controls, screenshots and console. Label fixtures as mechanical checks only.
- [x] Check whether the chosen implementation makes any existing code, helper paths, or docs redundant; remove them or create a concrete follow-up
- [x] Run required checks for touched scope:
  - [x] Ran full backend suite and compared all four failures to upstream (see closure): `make test-unit PYTHON=.venv/bin/python`
  - [x] Backend lint: `.venv/bin/python -m ruff check src/ tests/`
  - [x] UI (if touched): `pnpm --dir ui run lint`, `pnpm --dir ui exec tsc -b`, and `pnpm --dir ui run build`
- N/A — If agent tooling or project instructions are touched: `make skills-check`
- [x] If story metadata, ADR metadata, or methodology state changes: `pnpm methodology:compile`
- N/A — If evals or goldens are changed: run `/improve-eval` or equivalent mismatch investigation, classify all mismatches, and update `docs/evals/registry.yaml`
- [x] If UI is touched: verify the changed flow with browser tools in desktop and mobile views when possible (screenshots + console check); if blocked, follow `docs/runbooks/browser-automation-and-mcp.md` and record the blocker
- [x] Search all docs and update any related to what we touched
- [x] Verify adherence to Central Tenets (0-5):
  - [x] **T0 — Data Safety:** Can any user data be lost? Is capture-first preserved?
  - [x] **T1 — AI-Coded:** Is the code AI-friendly? Would another AI session understand it?
  - [x] **T2 — Architect for 100x:** Did we over-engineer something AI will handle better soon?
  - [x] **T3 — Fewer Files:** Are files appropriately sized? Types centralized?
  - [x] **T4 — Verbose Artifacts:** Is the work log verbose enough for handoff?
  - [x] **T5 — Ideal vs Today:** Can this be simplified toward the ideal?

## Workflow Gates

- [x] Build complete: implementation finished, required checks run, and human summary shared
- [x] Validation complete (B, revalidated after fixes)
- [x] Story marked done via `/mark-story-done`

> If this story is `Blocked`, replace the `N/A` values below with concrete blocker truth and rewrite `## Plan` around the unblock path or blocker reassessment work instead of stale implementation steps.

## Blocker Summary

N/A

## Blocker Evidence

N/A

## Unblock Condition

N/A


## Architectural Fit

DesignStudySection owns the draft. Reuse DesignStudyRound and GenerateRequest across the existing typed boundary. Check older records before extending any schema. Story 121 documents the original branching decision. ADR-002 governs placement. No separate replay decision was found in design notes.

## Files to Modify

- `ui/src/components/ContactSheetRow.tsx` (218), `DesignStudySection.tsx` (376), `CompositionBar.tsx` (239) — actions, draft state and visible inputs.
- `ui/src/lib/api/design-study.ts` (129) and `src/cine_forge/schemas/design_study.py` (145) — verify compatibility and update together only if needed.
- `src/cine_forge/api/routers/design_study_support.py` (164) — input resolution. Keep `design_study.py` (558, already over 500) limited to wiring. Check `src/cine_forge/services/still_image_prompt_compiler.py` (279) against the UI claims.
- Focused UI and router tests for round reuse and unsupported inputs.

## Redundancy / Removal Targets

Replace ambiguous “Regenerate from here” wording and consolidate competing reset paths. Remove the assumption that a boolean and the latest seed can express every draft.

## Notes

Conductor Scout 139, [Fil](https://github.com/MengTo/fil), inspired visible input provenance. No external code required.

## Plan

1. Lock the baseline with a focused new API regression file and UI draft tests (new files, 0 lines). First extract request preparation from generate_design_study into design_study_support.py and draft transitions from DesignStudySection into a typed helper. Extract the input controls and row actions before extending their long render functions. The router is 558 lines per make check-size. Keep it below 500 after extraction. Existing sizes are listed above. Exercise existing API (706 lines) and unit (401 lines) suites without enlarging them.
2. In ContactSheetRow and CompositionBar offer “Use directive only” and “Reuse round inputs”. Replace the latest-seed boolean with an explicit distinction between following the latest decision, a pinned filename and no seed. Keep the draft scoped to project, entity and type. Use one draft initializer for first use, reuse and reset. Confirm replacement of edits, support cancel, show source and removable previews, and disable generation while inputs need repair. Preserve the format dialog path and prevent double submission.
3. Validate against the current study and files in the support helper before round creation. Preserve existing provider routing and mock support. Reject invalid requests without mutating state. Verify the serialized request, persisted round and stubbed provider arguments. The existing GenerateRequest and DesignStudyRound fields suffice. No new public fields, events, dependencies or migrations. No new provider uploads.
4. Verify two historical rounds, distinct and absent seeds, legacy fields, unavailable assets and models, a file removed after load, entity switching, replay edits and cancellation. Test through EntityReferenceStudio on desktop and mobile with Playwright, normal API-created rounds, provider stub, screenshots and console checks. Follow docs/runbooks/browser-automation-and-mcp.md if blocked. Run the checks in Tasks and a runtime smoke test. Record Story 213 baseline input separately for methodology verification.

R7 and R12, spec:5.4 and ADR-002 favor visible choices within the current workspace. Story 121 makes directive branching intentional. A single shared draft avoids two diverging sets of form defaults. Model inference adds no evidence about identifier equality or file availability. The generation adapter accepts reference paths for some models but the Design Study route supplies none. Changing that would alter provider data sharing and is outside this plan.

## Work Log

20261229-1338 — Scoped from Scout 139 after reviewing Story 121, the composition handlers and the prompt-only generation call. No product behavior changed.

20261229-1351 — Exploration Notes. Reviewed Story 121, ADR-002, spec:4.10.2 and spec:5.4, the UI caller, router, prompt compiler and image adapter. Main regression risks are overwriting edits, stale seed selection, unsupported defaults and early writes. Existing reference lookup checks state membership but needs file checks. Phase 2 plan prepared for review. No implementation or provider calls.

20261229-1426 — Approved build. Extracted project prompt lookups into design_study_support (router 558 → 466 lines), kept existing provider family routing and mock support, and validated file membership and presence before writes. Shared draft logic replaces the latest-seed boolean and duplicated form setup. Round actions replace the ambiguous label from Story 121. A historical draft pins the original seed or its absence. Cancel, start fresh and explicit seed replacement preserve control. No schema changes or new image uploads.

- Node draft suite 3 passed. Design Study integration suites 10 passed, including unchanged persisted history and no provider call for invalid requests. Ruff, UI lint, TypeScript, production build and whitespace checks passed. Build retains a chunk-size warning.
- Full unit run 2,354 passed, 1 failed. The retained final-render frame byte comparison at tests/unit/test_final_render_provider_floor_contract.py:224 also failed with both backend files temporarily restored to HEAD. No change to the reference media. Formal validation remains open.
- Browser setup used sample_screenplay.fountain through ingest and world-building. An initial recall verification sent sample fixture context to OpenAI with model mock and received HTTP 404. Reran with outbound connections blocked, discovery verification stubbed, and a local image stub. No live image quality or model availability claim.
- API health 200, Vite and API started. Playwright Chromium at 1340 and 390 px on /study/characters/aria and /study/characters/noah. Keyboard and touch opened round 2. Two positive refs, one exclusion and the original seed survived a lighting-only edit despite a newer seed. Confirmed cancel, one POST, persisted history, directive shortcut, reset, seed replacement/removal, entity switch and reopening. Increased label contrast after screenshot review. No happy-path console errors. Temporarily removing a test seed after loading produced the expected 400, visible filename and unchanged history.
- Local evidence under ~/.codex/archives/scout139-story240 includes browser/aria.png and browser/noah.png, scripts and logs. Test servers stopped. Methodology checks use the existing primary Story 213 log temporarily because the base checkout alone fails two audit counters. No Story 213 changes retained. Next step is /validate 240.

### 20261229-1439 — Validation C, keep open

- High priority regression in DesignStudySection.tsx lines 81 and 219. A persisted generating status anywhere in history disables Generate for every draft. The route writes it before image generation (design_study.py lines 273–282). A temporary TestClient project with a successful stubbed round and then an OSError at the provider boundary returned 200 then 500. Reopening through a fresh app returned completed, generating. A direct successful API retry left completed, generating, completed. The UI still fails the enable condition. Distinguish live work from abandoned state, retain duplicate-submit protection, and test an interrupted request, restart and single retry.
- Lower priority regression in CompositionBar.tsx line 92. The sticky placement from Story 121 was removed for ordinary rounds. Restore it where space permits and verify long contact sheets on both viewport sizes without obscuring controls.
- AC1 met (two actions, cancel). AC2 met (ordered chips, pinned and absent seeds). AC3 partial (normal one-request persistence and entity switch pass, interrupted history prevents retry). AC4 met (unavailable model, invalid count and missing assets rejected). AC5 met (prompt-only explanation and stub arguments).
- Candidate ea0cf54 plus local delta. Fresh checks with linked CineForge dependencies passed: 33 focused backend tests including API and backfill, three Node draft tests, Ruff, UI lint, tsc -b, build and git diff --check. Evidence in ~/.codex/archives/scout139-story240/validate.log. Reused unchanged desktop and mobile Chromium runs from the driver-created sample project with provider stub. Console showed the deliberate missing-file 400. Full suite context from build: 2354 passed and one retained-frame byte mismatch also reproduced at baseline. Standalone methodology check fails the two existing audit counters. It passes with the primary Story 213 work log temporarily supplied. No skill changes. Advisory codex review failed with unsupported model errors on both attempts. Findings above are direct review and local evidence.
- Shared draft ownership and typed requests fit R7/R12, spec:4.10.2, spec:5.4 and ADR-002. No new AI compromise, redundant form path or wider architecture audit needed. The persisted status guard is a local regression. Considered learning review: include interruption cases whenever saved progress gates a later action. Fix both findings and revalidate before closure.

20261229-1442 — Approved fixes and revalidation. Both the manual router and automatic backfill can write the same history. Use a shared nonblocking writer lock and atomic state publication for those paths, keep polling readable and recover interrupted rounds without replaying paid work. Restore sticky placement when the panel fits, then check long sheets and short viewports.

### 20261229-1448 — Revalidation B, recommend close

Both prior findings are resolved. No remaining material Story 240 defect found in the local macOS checks. The status remains In Progress until separate closure.

- Recovery. A live writer now owns the entity directory while creating images, saving decisions or running automatic backfill. Readers see atomic snapshots and can distinguish an abandoned round from a slow provider. Reading reports abandoned work as failed without modifying files. The next edit records recovery. No automatic retry. A fresh TestClient after a simulated interruption kept the partial image. While the deliberate retry was in flight, polling reported generating and competing generation and decision requests returned 409. The separate backfill test showed another entity can progress.
- Research and limit. [Python flock](https://docs.python.org/3/library/fcntl.html#fcntl.flock) and [lock lifetime](https://man7.org/linux/man-pages/man2/flock.2.html) informed the nonblocking lock. Local independent handles confirmed contention. Locking the stable directory lets state files be replaced. This relies on Unix directory locks and cooperating writers. Windows and network volumes were not validated.
- Desktop and mobile. Fresh driver/API sample project, local provider stubs and external connections disabled. API health 200. An interrupted request was followed by a real Uvicorn restart. Playwright saw a failed round, an enabled retry, and exactly one request on two synchronous clicks. An earlier double-click reached the server twice and received a 409 on the duplicate, so the client now guards activation before React repaints.
- Eight-image sheet at 1440×900 held the editor at y=420 through 230 px of scroll. At 550 px high the editor flowed inline. At 390 px wide it stayed inline within x=41–349 after constraining the reference grid. Tall drafts and failed rounds stay inline. Both full reuse flows passed again including cancellation, explicit seed selection, entity changes and the expected 400 for the deliberately removed seed. No unexpected console errors. Test servers stopped.
- Fresh checks on ea0cf54 plus the uncommitted candidate with linked dependencies: 51 focused Python tests (Design Study, API, backfill and render accounting), 3 Node tests, Ruff, UI lint, tsc -b, production build and whitespace checks passed. Reused only baseline evidence for the unrelated video frame mismatch. No full-suite green claim. Methodology check uses the primary Story 213 log temporarily as before. CLI model review remained unavailable after the two documented unsupported-model responses. Manual review and reproducible tests cover both fixes. Evidence in ~/.codex/archives/scout139-story240/revalidation.
- All five acceptance criteria met. Shared state storage replaces separate router file handling. No new model behavior, schema or architecture decision. The work remains within ADR-002 and the existing spec:4 and spec:5 maintenance scope. No wider drift identified. Recommended next step is /mark-story-done 240.

### 20261229 — Closure after integration with main

Closed with Cam's approval after merging the Story 230 model defaults from 35428f2. Story 121 is Done. Both saved-input and directive-only actions remain available. Fresh drafts default to Nano Banana 2.1. The UI and server accept the new default and retain the historical Imagen and GPT-Image choices. No schema migration, AI quality evaluation or deployment.

- Fresh landing checks with PYTHONPATH=src, linked Python environment and frozen pnpm install passed. 98 focused Python tests covered Design Study, render accounting and Gemini image handling. Seven Node tests covered draft reuse and round status. Full Ruff, UI lint, tsc -b and production build passed. Vite reported a chunk-size warning.
- Fresh sample driver project, stubbed providers and outbound requests disabled. Verified API health, desktop and mobile reuse, missing-file refusal, interrupted generation followed by process restart, one request for two simultaneous activations and sticky behavior on a long sheet. Confirmed Nano Banana for the recovered round and GPT-Image for older saved compositions. The initial absent-study 404 and deliberate missing-file 400 were expected.
- Full unit run had 2482 passes and four failures. Reran those four with the working files identical to upstream 35428f2 and reproduced all four at the same assertions. These concern retained frame bytes, an Anthropic adapter function size, frozen video verifier source bytes and video dataset registry policy. No Design Study failure or change to that evidence. The scoped checks support closure under the proportional validation rule. No Story 213 overlay needed on this base.
- Evidence retained locally in ~/.codex/archives/scout139-story240/landing. The two checkouts used for landing are isolated from the shared primary directories.
