---
id: "247"
title: "Interactive Table Read & Performance Capture"
status: "Draft"
priority: "Medium"
ideal_refs:
  - "R5"
  - "R17"
  - "R7"
  - "R8"
  - "R10"
spec_refs:
  - "spec:4.10.5"
  - "spec:10.2"
  - "spec:10.3"
  - "spec:7.2"
adr_refs:
  - "ADR-002"
  - "ADR-003"
depends_on:
  - "199"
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

# Story 247 — Interactive Table Read & Performance Capture

**Priority**: Medium
**Status**: Draft
**Ideal Refs**: R5, R17, R7, R8, R10
**Spec Refs**: spec:4.10.5, spec:10.2, spec:10.3, spec:7.2
**ADR Refs**: ADR-002, ADR-003
**Depends On**: 199

## Goal

Let one actor perform an entire film, one role at a time. In The Mariner, read Rose opposite an AI Mariner. Switch roles and hear your own Rose cue you. Keep the acting choices from both performances while auditioning each through its separately cast voice.

[Story 199](story-199-casting-table-read-reference-loop.md) supplies cast voices and selectable takes. This story owns performing against the script. [Story 244](story-244-directed-radio-play.md) can use the selected takes and timing for assembly. Recording a scene should work independently of a finished mix.

## Actor feedback and first trial

Gillian Marsollier volunteered to test with her script *Liberty and Church*. Her concern is that hearing a polished reading too early can lock an actor into someone else's delivery. She also identified the opposite opportunity. An unexpected choice from a scene partner gives the actor something fresh to listen and react to. The actor decides which experience serves this pass.

The primary use is one performer creating the entire cast. Practice is also useful. Preserve time for exploration and rehearsal before recording. Cam suggested an optional way to hear the cast voice without hearing anyone perform the actor’s lines.

## Acceptance Criteria

- [ ] Choose a role and starting line. Follow the highlighted script at scene pace or advance one line at a time. Hear selected performances for other roles and clearly identified AI stand-ins wherever those takes are missing.
- [ ] For unrecorded partners, choose a flat read with minimal interpretation or a performed read with a clear acting choice. Mix these per role. Keep the actor’s own cues silent in both modes, including the first pass.
- [ ] Repeat an exchange with a different plausible interpretation from one partner without previewing or naming the choice to the actor. Hold words, voice identity and other partners fixed. Let the actor replay the exact cue they reacted to with their take. Variation is opt-in and never overwrites a selected performance.
- [ ] Rehearse without recording. With explicit microphone permission, arm a role, see when capture is active and record on its highlighted cues without hearing its placeholder over the actor. Preserve early entrances, pauses and trailing words. Stop releases the microphone.
- [ ] Jump back to any cue, replay its lead-in, record repeatedly and compare takes in context. Select or restore an earlier take after reopening. A cancelled or failed recording leaves prior takes and selections intact.
- [ ] Perform both sides of the elevator exchange in successive passes. A selected Rose take replaces her stand-in when recording Mariner. Changing Mariner leaves Rose’s audio and casting intact. Repeat for any role across scenes.
- [ ] With permission for both the performance and target voice, audition the same take in the original and cast voices. Hear the actor’s intended timing, hesitation, emphasis, breaths and emotion while recognizing the cast character. Keep the original and all alternatives. If conversion is unavailable or unauthorized, explain why and keep the original playable without sending it for conversion.
- [ ] Reopen the selected performance at the same script beat through the Story 244 handoff. Preserve line and scene version, character, performer, original take, derived audio, voice identity, timing, permissions and selection history separately.

## Actor trial

Use the *Liberty and Church* pilot, “Into the Fire,” for Gillian’s test. A candidate is the early BEL Inc. office scene. Play Dante while Cassandra addresses her first neutrally, then with concern or impatience. Keep Joaquin fixed. Let Gillian choose another passage. Ask what she heard, whether it changed her response, whether anything boxed her in, and which version she would keep. Record her observations separately from automated scores. She has volunteered, and the trial has yet to happen.

Cam’s optional preview experiment lets the actor hear the assigned voice on unrelated text or skip it entirely. A performer who also directs can use Story 199 to change the voice. Ask separately whether the preview helped shape the character or constrained discovery. Treat this as a proposal until tested.

## Out of Scope

Live multi-user sessions, actor recruitment, training or cloning a voice, final mixing and picture lip sync.

## Eval Ladder Context

The Story 199 audition work (local attempt 085) tests directed synthetic readings. It does not establish that changing voice preserves a human performance. No dedicated transfer test was found in the registry. Defer the whole-film test until a two-role scene survives capture, conversion, retaking and reopening. Then rerun in the assembled radio play.

## Approach Evaluation

- **Single-call baseline / AI-only** — Measure a permitted one-call audio transformation against a text-only directed read. Record availability, cost and latency. A model cannot grant microphone permission or own durable selection history.
- **Pure code** — Play and record isolated original takes against scripted cues. This is the fidelity control and supports rehearsal without conversion.
- **Hybrid** — Compare optional conversion of a stored take with the baseline, keeping transport, rights checks and selection deterministic. Reuse casting references and evaluate the screening recorder for cue capture.
- **Decision test** — Record two deliberately different deliveries of identical words. In blind playback, ask the actor and director to match each converted version to its source and independently identify the cast voice. Check transcript, entrances, pauses, clipped tails and partner bleed. A convincing voice with the wrong delivery fails. Keep C5 capability gating on hold and require human selection.

## Tasks

- [ ] Register and measure the baseline first with authorized material. Agree on listening and timing thresholds before evaluating alternatives. Investigate mismatches with `/improve-eval`, correct faulty goldens, document verified results and reassess acceptance.
- [ ] Test the listening exercise independently of voice conversion. Save the partner cue references with each pass. Verify flat, performed, mixed and exact replay behavior. Compare actor feedback with delivery ratings without treating a stronger emotion score as a better flat read.
- [ ] Define typed take links and permissions, then connect storage, API, script transport, microphone capture, comparison and selection in one usable scene.
- [ ] Test permission denial, interruptions, overlaps, retakes, reload and export to the assembly contract. Verify desktop and mobile with real microphone playback in a normally created Mariner project. Capture screenshots and console evidence.
- [ ] Check whether the chosen implementation makes any existing code, helper paths, or docs redundant; remove them or create a concrete follow-up
- [ ] Run required checks for touched scope:
  - [ ] Backend minimum: `make test-unit PYTHON=.venv/bin/python`
  - [ ] Backend lint: `.venv/bin/python -m ruff check src/ tests/`
  - [ ] UI (if touched): `pnpm --dir ui run lint`, `pnpm --dir ui exec tsc -b`, and `pnpm --dir ui run build`
- [ ] If agent tooling or project instructions are touched: `make skills-check`
- [ ] If story metadata, ADR metadata, or methodology state changes: `pnpm methodology:compile`
- [ ] If evals or goldens are changed: run `/improve-eval` or equivalent mismatch investigation, classify all mismatches, and update `docs/evals/registry.yaml`
- [ ] If UI is touched: verify the changed flow with browser tools in desktop and mobile views when possible (screenshots + console check); if blocked, follow `docs/runbooks/browser-automation-and-mcp.md` and record the blocker
- [ ] Search all docs and update any related to what we touched
- [ ] Verify adherence to Central Tenets (0-5):
  - [ ] **T0 — Data Safety:** Can any user data be lost? Is capture-first preserved?
  - [ ] **T1 — AI-Coded:** Is the code AI-friendly? Would another AI session understand it?
  - [ ] **T2 — Architect for 100x:** Did we over-engineer something AI will handle better soon?
  - [ ] **T3 — Fewer Files:** Are files appropriately sized? Types centralized?
  - [ ] **T4 — Verbose Artifacts:** Is the work log verbose enough for handoff?
  - [ ] **T5 — Ideal vs Today:** Can this be simplified toward the ideal?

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

## Architectural Fit

ADR-002 supports entering a rehearsal directly. ADR-003 places acting intent with Character & Performance. Neither specifies capture or voice conversion. Define Pydantic contracts before crossing the API boundary. Keep recording sessions in a focused module and reuse casting for voice and take identity.

## Files to Modify

These paths and sizes reflect the in-progress Story 199 prototype. Verify availability against the landed implementation before building.

- `src/cine_forge/schemas/casting.py` (112 lines), `services/casting.py` (286) and `api/routers/casting.py` (50) under the same package for take references, selection and handoff.
- `ui/src/pages/RadioPlay.tsx` (67) to open a focused rehearsal component. Inspect `ui/src/components/screening/recording.ts` (114) for reusable microphone handling.
- Add capture tests, browser coverage and a transfer evaluation in `docs/evals/registry.yaml`.

## Redundancy / Removal Targets

Avoid a second take store or parallel casting picker. Consolidate shared recorder plumbing only if commentary and isolated dialogue both retain their intended behavior.

## Notes

The local CineForge checkout has six identical imports of `L_C_Sept.2.25.docx` (SHA-256 prefix `d8d7f66ea6f2a36d`). Check the intended revision before the trial. Use normal project import for product testing. The [existing script snapshot](../../tests/fixtures/liberty_church_2/prod_snapshot_2026-02-19/input_content.txt) is for locating the passage.

Recording permission and permission to process a take with an external provider are separate. The choice of provider and acceptable transfer quality remain open.

## Plan

Use the Mariner elevator exchange for a technical check of both roles. Prioritize the Liberty and Church listening trial for actor feedback. Expand to the full screenplay after the actor can retake one cue without disturbing the other role. Confirm implementation details during build planning.

## Work Log

20270102-0920 — Created from Cam’s self-tape discussion. Linked casting and radio play. Draft pending evidence for human performance transfer.

20270102-0941 — Added Gillian’s flat and varied partner reads, her preferred pilot and a listening trial. Kept Cam’s unrelated voice preview separate from her requests.
