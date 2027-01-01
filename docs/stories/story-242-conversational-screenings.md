---
id: "242"
title: "Conversational Screenings with the AI Assistant Director"
status: "Done"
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
**Status**: Done
**Ideal Refs**: R4, R5, R7, R10, R13, R14
**Spec Refs**: spec:5.4, spec:10.1, spec:10.3, spec:9.1, spec:4.5
**ADR Refs**: ADR-002, ADR-003
**Depends On**: 241, 096, 097, 166

## Goal

Watch a scene on repeat, record commentary over a whole cut without interruption, or talk and try changes as you go. No modes. The assistant listens when invited, stays silent during ordinary comments and only joins the conversation when addressed. Pausing alone never requests a response. The assistant director can challenge a suggestion while leaving the director in charge.

## Acceptance Criteria

- [x] Make recording opt-in with visible state, stop and discard controls for unsaved capture. Offer typed feedback without a microphone. Separate commentary from program sound and disclose what is retained before recording.
- [x] During uninterrupted playback, collect positive, negative and uncertain reactions silently. Afterward present a review grouped by moment with replay, editable interpretations and deferred questions. Silence is not approval.
- [x] Track media time independently of elapsed conversation time, including seeks, playback speed, repeats, delayed reactions and cut changes. Resolve “her” against actual footage where supported. When evidence is weak, offer neighboring moments or ask.
- [x] Pause on Rose’s glance. Spend ten minutes discussing a different angle, a shorter pause and an unrelated later scene. Keep the glance anchored, attach the aside to its own target and return to the same frame. Keep the source cut when previewing alternatives.
- [x] In live conversation, separate “keep the glance”, “try moving the camera”, “maybe shorten the pause” and a withdrawn idea. Review independently, preview a supported edit, accept or undo it and resume. Unavailable edits stay proposals. Never execute speculative discussion.

## Out of Scope

Always-on monitoring, inferring intent from unspoken reactions or requiring 3D to conduct a screening.

## Eval Ladder Context

Estimated scene durations alone cannot identify what was onscreen during a reaction. No scored end-to-end result for this path yet. Use the Mariner elevator scene as the first rehearsal before claiming film-wide coverage.

## Approach Evaluation

Compare a single transcript plus available footage with playback event anchors and replay evidence. Test a late comment across a cut, a seek and an ambiguous pronoun. Code owns clocks. Compare bounded candidate selection with open dialogue for ambiguous references. Judge attribution, missed praise, false commitments and interruption burden.

## Architectural Fit

ADR-002 leaves the entry point optional. ADR-003 keeps direction upstream of compiled prompts. Neither specifies this feature's storage or interaction details.

## Files to Modify

- Use `src/cine_forge/schemas/timeline.py` (36 lines) for scene identity. Keep session capture separate from `ui/src/components/FinalOutputViewer.tsx` (422 lines).
- Define any new cross-layer contracts in Pydantic first. Resolve exact service, API, UI and test files at build planning. Run `make check-size` before selecting owners and extract from oversized components before adding logic.

## Redundancy / Removal Targets

Reuse Chat About This, proposals and Story 241. Avoid a second assistant transcript or review inbox.

## Tasks

- [x] Capture the acceptance example through the normal project pipeline. Compare the simplest baseline before choosing infrastructure.
- [x] Deliver the same operation headlessly and in the product. Inspect the resulting media or decisions and their lineage after reopening.
- [x] Verify desktop and mobile through the normal API with screenshots and clean consoles. Run affected schema, unit, lint, type and build checks.
- [x] Classified qualitative mismatches and repeated the Mariner probe. No scored evaluation or model adoption benchmark was run.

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

Approved with one continuous screening. One screening per viewed cut version, with optional pinned discussion. Start with the microphone off. A scene loop uses the assembled scene bounds. Open discussion only when requested. Keep the viewing position separate from the subject of a later aside. Return to the original frame even after replaying an alternative. Keep discussion inline below the picture at both sizes so neither a chat pane nor a mode switch is required.

1. **Contracts and clock.** Start with new `src/cine_forge/schemas/screening.py` and `tests/unit/test_screening.py`. Include immutable cut identity, visit, elapsed and media times, playback state, pinned range, speaker, source turn, evidence refs, editable proposal and review state. Exercise 10 minutes paused, a seek, a loop, 2× speed, a late comment across a cut, an aside and a version switch. Require correct cut and visit or an unresolved result. FinalOutputArtifact (109 lines) and services/decision_evidence.py (99) already supply actual clip ranges. Timeline estimates cannot replace them.

2. **Headless and player path.** Add focused services/screening.py and api/routers/screening.py, mount beside the choices router in api/routers/intent_mood.py (325). New ui/src/lib/screening.ts and components/screening/ controls connect through components/FinalOutputPlayer.tsx (59). Track position using player events, separate elapsed time and presented frames when possible. Typing must work without recording permission. Preserve the cut through pauses and continued playback. Stop microphone tracks on stop, version change or departure. Guard unsaved work and prevent cross-project carryover.

3. **Capture and retention.** Before recording, explain precisely what stays local, what leaves the device and what becomes permanent. Default to local unsent drafts, microphone only, with visible stop and discard. Do not mix player audio into the recording. Test headphones and room echo separately. Bound long recordings with local chunk storage, space warnings and recovery. Discard unsent bytes and drafts. Require explicit send or review before transcription. Sent conversation turns follow existing transcript retention in schemas/conversation.py (50). No raw audio in project history by default. Preserve access to typed review after denied permission, no transcription support or a failed request.

4. **Assistant director.** Before model selection run live discovery and check exact supported inputs, pricing, privacy and access. A new ai/screening.py should compare a single tool-free response on timed commentary and available footage with grounded candidate ranges and optional bounded selection per docs/decision-models.md. Code maintains time, identity and permissions. A classifier may rank provided moments, while open dialogue handles subtext. Ask about ambiguity when evidence is missing. Only answer explicit requests. Test real multi-turn conversation, delayed praise, criticism, uncertainty, unrelated asides and withdrawals before claiming quality. Register scored evidence with provenance and mismatch review. No automatic provider fallback or unsupported perception claims.

5. **Review and apply.** Group editable suggestions by moment, replay evidence and separate preservation from changes, unresolved questions and withdrawn ideas. Reuse Story 241 choices and history via ui/src/lib/directorial-intent.ts (92) and services/directorial_intent.py (161). Link confirmed proposals to their source turn and authored version. Preview a shorter pause by skipping a selected interval locally, compare with the original, save the approved timing direction and allow undo. The preview never rewrites the source cut. Keep unsupported camera changes pending. Require explicit action for every accepted change, even under autonomous project settings. No writes through ordinary chat tools during discussion.

6. **Validation and fit.** All proposed new files start at zero. make check-size flags ai/chat.py (2288), api/app.py (755), api/models.py (655), ai/artifact_editing.py (530), chat-store.ts (517), ChatPanel.tsx (439) and FinalOutputViewer.tsx (422). Keep only scene bounds wiring in FinalOutputViewer and leave the other large owners untouched. Keep the only permanent decisions in Story 241 and reuse conversation storage. Test session API isolation, cancellation, replay, revision conflicts, no edits before acceptance and fresh reload. Run affected tests, full unit and Ruff, UI lint/types/build, methodology checks and Playwright on a driver-produced film at desktop and mobile widths with screenshots and console inspection. Use the browser fallback runbook for a documented blocker. Reuse existing dependencies. Provider checks are recorded below.

## Work Log

20270101-1055 — Captured the director's workflow against 241, 096, 097, 166. Estimated scene durations alone cannot identify what was onscreen during a reaction. Next step is the Mariner comparison above.

20270101-1122 — Exploration and plan. Story 241 landed as 9a6c4c6. Reviewed 096, 097, 166, ADR-002/003, design principles, spec 4.5/5.4/9.1/10.1/10.3 and C5. Keep screening optional and preserve approved upstream decisions. The chat edit tool applies immediately in autonomous mode. Use a tool-free discussion with explicit review instead. No existing runtime audio transcription path found. [Clock probe](../research/story-242-screening-clocks.md) confirmed loss of both example anchors in ordinary chat payloads and independent capture and media clocks. No paid calls or product implementation. Next gate is approval of the workflow, retention and API plan.

20270101-1124 — User approved one continuous screening, optional microphone and natural pauses. No mode picker or automatic response on pause. Implement clock, privacy and draft review first.

20270101-1128 — Implemented the player, microphone, assistant and review as one continuous screening. The microphone starts off. Recording alone never opts into transmission. Auto-transcription and addressed voice replies require separate explicit choices. Pause and ordinary comments stay quiet. Timing uses measured media position at onset or first keystroke, a repeated visit number, elapsed time, an editable range and optional discussion pin. Original cut identity remains immutable. The panel handles project or cut changes without carrying over permission. Tab memory can recover a draft after internal navigation, not reload. Local audio is bounded at 96 MiB per cut. The client warns before leaving unsent material. Microphone sound detection, room echo, background throttling and long uninterrupted film sessions need real-world checks.

20270101-1130 — Added typed project GET/POST /screenings and POST /screenings/transcribe below the existing project router. Only explicitly submitted text becomes a Conversation. Stills are opt-in. Typed asks include up to 30 recent turns. Voice requests use addressed context only. A review handles up to 500 notes and 120,000 characters with up to 40 AI suggestions. For longer sessions save smaller batches. The tool-free adviser supports nuanced responses while clock mapping and permissions remain deterministic. No bounded classifier was needed for human-selected moments. Existing Story 241 choices now carry note and proposal IDs and explicit undo via deactivation. A lock still requires release. Local skip previews restore the original position and do not edit the exported video. No duplicate approval inbox, automatic tool or new dependency. See [provider and timing evidence](../research/story-242-screening-clocks.md).

20270101-1133 — Restarted the backend and used the original Story 194 driver project through /api/projects/open. Health returned 200. Chromium desktop 1360 and narrow 390 screens covered typed notes, an explicit live question, replay, temporary skip, return to the 2.25s playhead, manual choice, undo, note timing corrections, scene repeat, microphone consent, discard, history and re-opening. Advancing the browser clock ten minutes kept both notes at 0.75–2.75s. The aside moved to 4.75–6.75s and a third visit returned to the first interval. Discuss here retained the earlier subject after seeking. The standard chat overlay needed dismissing when resizing. Browser audio came from a synthetic WAV device. One addressed question transcribed verbatim and produced a practical trim suggestion. The local-only trial sent zero screening requests. No user mic used. Screenshots and clean console captures in output/story242-evidence include desktop.png, mobile-consent.png, mobile-review.png, reopened.png, undo.png and adjusted.png. Synthetic Mariner provider probe results and remaining uncertainty are in the research note.

20270101-1134 — Build handoff. Updated the 241 fixture for the new optional screening references after two shape mismatches. Reran 85 focused unit tests plus two Node clock tests successfully. Full make test-unit PYTHON=.venv/bin/python rerun returned 2,530 passed and only the same four unrelated baseline failures documented in Story 241 (render byte reproducibility, provider size, frozen GPT-6.1 bytes, video dataset quarantine). Ruff, UI lint, tsc -b, production build and diff checks passed with existing Vite chunk warning. Reviewed typed contracts, durable provenance, explicit authority, existing owners and removal targets. Next step is independent validation, including a physical microphone and room acoustics if available.

20270101-1141 — Validation and closure. Independent in-session review (no separate Codex chat) found that delayed transcription could inherit a newer sharing grant, busy requests could leak into a later question, and follow-ups could erase earlier suggestions. Reproduced retroactive sharing in Chromium with simulated speech and delayed mocked responses. After checking permission at speech onset and delivery, enabling replies late produced zero requests and enabling stills late sent only text. Busy questions stay local. Follow-up API regression went from red to green. Merge by note, subject and intent so independent actors survive, with withdrawals taking precedence. Reviewed the fixes with the same reviewer and covered identical directions to different actors in the test.

Validation grade A for the scoped path. No outstanding material findings. ADR-002 and ADR-003 still fit the optional player entry and explicit upstream choices. Reran PYTHONPATH=src .venv/bin/python -m pytest on screening and directorial_intent unit files (49 passes), two Node clock tests, Ruff, UI lint and production build. Reused the full suite baseline above for unaffected paths. Rechecked 1360 and 390 px on Story 194 cut 3 with clean consoles, ten-minute pause, separate aside, pinned return, reopening and no uploads for local recording and discard. Physical room echo remains unverified. All five acceptance criteria passed at the described scope. Closed for landing.
