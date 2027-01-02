---
id: "199"
title: "Casting and Table Read Reference Loop"
status: "Done"
priority: "Medium"
ideal_refs:
  - "vision-level preference: voice-first as ultimate expression"
  - "R4 (creative conversation)"
  - "R5 (full spectrum of human involvement)"
  - "R8 (professional-grade production artifacts)"
  - "R11 (production readiness per scene)"
  - "R17 (real-world assets as first-class inputs)"
spec_refs:
  - "spec:3.3"
  - "spec:4.10.5"
  - "spec:4.10.6"
  - "spec:5.4"
  - "spec:7.2"
  - "spec:10.3"
adr_refs:
  - "ADR-003"
depends_on:
  - "023"
  - "029"
  - "097"
category_refs:
  - "spec:3"
  - "spec:4"
  - "spec:5"
  - "spec:7"
  - "spec:10"
compromise_refs:
  - "C5"
  - "C6"
input_coverage_refs: []
architecture_domains:
  - "creative_direction_and_chat"
  - "generation_and_visualization"
roadmap_tags:
  - "casting"
  - "table-read"
  - "voice-reference"
  - "character-performance"
  - "ideal-update"
legacy_system: ""
---

# Story 199 - Casting and Table Read Reference Loop

**Priority**: Medium
**Status**: Done
**Ideal Refs**: voice-first preference, R4, R5, R8, R11, R17
**Spec Refs**: spec:3.3, spec:4.10.5, spec:4.10.6, spec:5.4, spec:7.2, spec:10.3
**ADR Refs**: ADR-003
**Depends On**: Story 023, Story 029, Story 097

## Goal

Decide and capture the first coherent casting/table-read loop for CineForge: shaping a character's look and voice through conversation, auditioning voice reads, preserving voice/reference assets, and eventually feeding those references into downstream generation or real-world production handoff. The inbox contains both a "Table Reads" feature idea and an "Update Ideal" note about casting as a zero-limits workflow. This story preserves that product direction without pretending it should interrupt the current scene-generation defect lane.

## Eval Ladder Context

- **Root Ideal need**: the Ideal already says the final form is voice-first creative iteration, and R8/R17 include character-specific dialogue voices plus real audio references.
- **Parent evidence**: Story 023 made Character & Performance a real concern-group surface, Story 029 made uploaded assets origin-agnostic, and Story 097 enabled upstream artifact editing through chat.
- **Measured failure mode**: no current implementation gives a creator a table-read/audition loop where voices can be tried, selected, and preserved as character/performance references.
- **Child boundary**: first decide whether this requires an Ideal/spec update, then define a minimal first slice such as stored voice-reference artifacts plus a generated table-read sample for one scene.

[Story 247 — Interactive Table Read & Performance Capture](story-247-interactive-table-read-performance-capture.md) supplies an actor-led way to record and retake lines against the cast voices selected here.

## Acceptance Criteria

- [x] Before exposing generated auditions, check technical faults and use an independently qualified listener to evaluate requested changes. Test false acceptances, failures and uncertainty. Preserve prior decisions and bound retries by consent and budget.

- [x] Compare candidates on the same lines, then audition pairs in context. In the Mariner elevator exchange, keep Rose fixed while swapping Mariner, then restore an earlier pairing. Preserve voice identity separately from physical casting and the chosen delivery of each line.
- [x] Demonstrate how selected reads and their provenance would pass to [Story 244](story-244-directed-radio-play.md). A table read remains useful on its own.

- [x] The story records the product decision: whether casting is already fully covered by the current Ideal/spec or needs an explicit Ideal/spec clarification.
- [x] If the Ideal/spec needs clarification, the update distinguishes vision-level preference from compromise-level implementation.
- [x] A first-slice proposal defines the artifact contract for voice/casting references, including source, consent/provenance, character linkage, scene linkage, and downstream use.
- [x] Current provider capability is checked before implementation: whether video generators can consume voice references today, and whether audio/table-read generation should be useful even before that.
- [x] The proposed UX keeps the user in the creative loop: audition, compare, select, revise, and preserve prior variants.
- [x] The story explicitly separates this from full dialogue dubbing, final sound mix, or voice-cloning policy beyond a safe first slice.

## Out of Scope

- Implementing full voice cloning, final dialogue audio, or video generation with voice conditioning in this Draft story.
- Changing current render/previz providers.
- Solving character visual reference packs; Story 197 owns visual references.
- Broad legal/policy work beyond documenting consent/provenance requirements for a future slice.

## Approach Evaluation

- **Simplification baseline**: Treat voice/casting as free-form notes in Character & Performance. That loses audition artifacts, selected references, and downstream provenance.
- **AI-only**: A model can generate casting suggestions or sample table-read copy, but durable references, asset storage, and playback/selection need code and schemas.
- **Hybrid**: Likely best for implementation. AI proposes casting/voice options and generates/readbacks where supported; code owns artifacts, provenance, playback, and selection.
- **Pure code**: Insufficient for creative voice/performance suggestions, but useful for asset persistence and UI comparison.
- **Repo constraints / ADRs**: ADR-003 organizes Character & Performance as a concern group and treats uploaded audio as a first-class asset under R17. Capability gating C5 still applies: roles/models must not pretend to perceive or generate audio beyond actual capability.
- **Existing patterns to reuse**: Character & Performance artifacts, injected assets, direct artifact editing, chat proposal flow, animatic/audio track patterns from Story 027, and provider capability discovery/live smoke.
- **Eval**: No maintained eval exists yet. The first implementation should define a small judgment surface: does a table-read sample preserve exact dialogue, selected voice traits, character linkage, and playback usability?

## Tasks

- [x] Review `docs/ideal.md`, `docs/spec.md`, ADR-003, Story 023, Story 029, Story 097, and any current audio/voice artifact support.
- [x] Decide whether to update the Ideal/spec for explicit casting/table-read language, and make that update if warranted.
- [x] Research current provider capability only enough to classify now-vs-future: voice generation, voice cloning/reference input, and video-generation voice-reference inputs.
- [x] Draft a minimal first-slice story or promote this story after the artifact boundary is concrete.
- [x] Define candidate artifact metadata for character voice/casting references and selected table-read variants.
- [x] Check whether the chosen implementation would make any existing code, helper paths, or docs redundant; remove them or create a concrete follow-up.
- [x] Run required checks for touched scope:
  - [x] Backend minimum: `make test-unit PYTHON=.venv/bin/python` if backend code changes
  - [x] Backend lint: `.venv/bin/python -m ruff check src/ tests/` if backend code changes
  - [x] UI (if touched): `pnpm --dir ui run lint`, `cd ui && npx tsc -b`, and `pnpm --dir ui run build`
- [x] If story metadata, Ideal/spec, ADR metadata, or methodology state changes: `pnpm methodology:compile` and `pnpm methodology:check`
- [x] If evals or goldens are changed: run `/improve-eval` or equivalent mismatch investigation, classify all mismatches, and update `docs/evals/registry.yaml`
- [x] If UI is touched: verify desktop and mobile views for the affected character/performance surface
- [x] Search all docs and update any related to what we touched
- [x] Verify adherence to Central Tenets (0-5):
  - [x] **T0 - Data Safety:** Are voice/audio assets handled with provenance and consent?
  - [x] **T1 - AI-Coded:** Is the artifact boundary clear?
  - [x] **T2 - Architect for 100x:** Does the design avoid overfitting to today's video-provider limits?
  - [x] **T3 - Fewer Files:** Does it reuse existing asset and performance surfaces?
  - [x] **T4 - Verbose Artifacts:** Are casting choices and variants preserved?
  - [x] **T5 - Ideal vs Today:** Does this move toward the voice-first creative loop?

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

## Architectural Fit

- **Owning class/module**: Character & Performance owns creative intent; injected assets own origin-agnostic audio/reference storage; timeline/track surfaces may later consume table-read audio.
- **Data contracts**: Any voice/casting reference must be schema-first before API/UI usage. Provenance and consent/source fields are acceptance-critical.
- **File sizes**: likely later watchpoints include Character & Performance UI, artifact detail viewers, injected asset services, and any audio-generation transport.
- **Decision context**: ADR-003, existing Ideal voice-first language, and the inbox's table-read/casting notes.

## Files to Modify

- `docs/stories/story-199-casting-table-read-reference-loop.md` - decision/work log
- `docs/ideal.md` and `docs/spec.md` only if the product decision requires explicit casting/table-read clarification
- `docs/reports/story-199-casting-table-read-reference-loop/` - capability/decision brief if researched
- Future implementation likely touches schemas, injected assets, character-performance UI, artifact detail viewers, and audio/provider clients

## Redundancy / Removal Targets

- Any future separate "voice reference" or "casting" note that does not distinguish itself from this loop.
- Free-form-only character voice notes if a first-class voice-reference artifact lands later.

## Notes

- This story starts Draft because the first honest step is product/spec shaping, not code.
- The feature can still be valuable before video models accept voice references: writers and directors can use table reads to audition performance and hand audio direction to real collaborators.

## Plan

Director approved 199 followed by 244 and the script-led UI with expandable timeline. Build 199 as the first usable audition loop. Scout 025 compares voice systems, including local constraints and provider access. The earlier proposal below is superseded by this implementation plan.

1. Start from scene/timeline versions. Preserve all spoken text, expose possible action lines and speaker corrections, keep audition permission separate from recording rights. Define schemas/casting.py first.
2. New ai/speech.py and services/casting.py provide hosted prebuilt voices, local authorized audio and immutable isolated takes. New api/routers/casting.py mounted via intent_mood.py (331). Store selected voice identity separately from take and visual casting. Compare pairs without re-rendering a fixed actor and restore selections by version. No clone training, deployment or new dependencies.
3. ui/src/App.tsx (84) and pages/ProjectHome.tsx (216) mount a focused RadioPlay page, components and typed client. Reuse project assets and Story 243 candidate isolation. No additions to CharacterPerformancePanel (437), SceneWorkspacePage (1030) or injected_assets service (811). Check-size and dependency exploration recorded with 244. Validate with tests/unit/test_casting.py, browser desktop and mobile, existing project, listening and consent checks. 244 owns the mix. The earlier decision notes follow.

1. Check the remaining spec gaps against the audition and radio play language in R8, R10 and the Ideal opening.
2. Check current provider capability at a bounded level.
3. Define the minimal artifact and UX slice for a future build.
4. Promote to Pending only after the first slice is concrete.

## Work Log

20260430-1133 - story-created: created from approved inbox triage for the Table Reads note and the casting Ideal update note. Status starts Draft because the product and capability boundary needs shaping before implementation. Next step: refine through `/build-story 199` or a focused product/spec pass.

20270101-1055 — Added paired auditions and independent casting choices. The Ideal now includes audition-first direction. Confirm voice access and consent boundaries before building the sample.

20270101-1211 — Approved scope expansion. Reread 023, 029 and 097 integration points, ADR-003, asset paths and typed Mariner extraction. All upstream dependencies Done. Story 244 has the read-only script and track baseline. Scout 025 opened. Active provider catalog exposes Gemini 3.8 Flash TTS. Require explicit text submission and use first-party stock voices or cleared performances. User requested research on local cloning, not installing or training a model.

20270101-1222 — Director requires an independent audio check before completing 199 or 244. No current listener, prior native scores or audio-specific ADR. Story 226 tests stills. New audio-understanding quality pilot at d015c18 plus hashed worktree inputs. Use Google generateContent gemini-4-carbon, gemini-4-neon and gemini-3.8-flash at medium thinking (4096 total output), OpenAI chat gpt-audio-1.5 text output (512, no reasoning control). Exact standard endpoints, no tools, sampling overrides, caches or routing. Prompt JSON on OpenAI, schema on Google. One unscored control twice for access, native contract and parity, then one pass on the same blinded six CREMA-D consensus emotions and ten controlled edits. Serial, no automatic retry, hard USD 5 cumulative including probes, reserve before request, retain unknown exposure. Stop each arm at transport failure. Log latency, usage and served ID. Only public licensed recordings and synthetic lines. Provider retention applies, no ZDR assumption.

Require exact structured verdict and concrete audible evidence. Review evidence independently against human votes and transformation facts. At least 5/6 emotion and 8/10 edits with zero false accepts and complete responses for advisory review. No production authority from this pilot. If no qualifier, restrict generator diagnostics to demonstrated axes with independent measurements and human review. Compare gemini-3.8-flash-tts and gemini-3.8-flash-lite-tts stock voices on identical original text, neutral then small pitch increase and restrained irritation. Blind origins. Check actual pitch, wording, voice and direction separately. Same-provider bias precludes adoption. No script, local voice, defaults or commits. Require further held-out and scene calibration before automatic rejection or retries.

20270101-1225 — Added catalog-confirmed gpt-6.3-astra before probes. Native Responses, medium, 4096, strict schema, same gates and budget. Use a synthetic silence access control, no corpus leakage.

20270101-1226 — Confirmed real audio input on four listener arms. Flash invented speech on two digital silence probes. GPT-Audio declined structured listening and stopped at the native probe. For independent generation include gpt-audio-1.5 via Chat Completions with alloy, 1024 output tokens and identical directions. Separate output capability from listening refusal. Google stock Kore via Interactions. Each generator gets three short takes, no retries. No submitted source material from a production. Score blinded controls before reviewing these takes. No acoustic authority on invented evidence.

20270101-1228 — Audition UI passed desktop 1360 and mobile 390 layout checks, cast dialog and clean application consoles in the existing Story 194 project. Screenshots in output/story199-evidence. The Mariner 64 casting endpoint reads 13 scenes but project summary rejects a pre-existing media validation artifact lacking target. No data conversion or schema bypass. Added server-side protection against stock name collisions and discarded generated digital silence, rail clipping and sustained high pure tones before publishing takes. These narrow checks do not certify acting quality. Offline focused suites passed. Native comparisons in progress.

20270101-1229 — Neon cleared the numerical pilot with 6/6 and 9/10. Review against source material supports an advisory generation trial. Use Neon on all synthetic pairs and Astra as independent pitch corroboration because both got all three pitch controls right. Astra's acting verdicts remain diagnostic only. Preserve disagreements. Compare approximate two-semitone direction with median F0, flag unchanged, downward and excessive pitch, report exact shifts and listen to each sample. Record loudness in code. No automated promotion from this experiment.

20270101-1234 — [Attempt 072](../evals/attempts/072-native-listening.md) completed the pilot and nine synthetic takes. Neon 6/6 emotion and 9/10 edits with no false accepts on the controls. Both listeners then accepted a measured +7.21 semitone change for a +2 request. Keep automatic approval and paid retries blocked. The closest magnitude came from Lite (+2.06). Google returned completed stateless audio without interaction IDs, OpenAI returned PCM with unknown header length. Recovered both from the initial receipts without another call. Strengthened receipt replay and verified unchanged results. Story remains in progress pending independent scene calibration and safe integration. The existing Ideal covers casting, with operational constraints now in spec:4.10.5 and 4.10.6.

20270101 — Director requested blind personal calibration and a focus on clear failures. [Attempt 073](../evals/attempts/073-audition-calibration.md) compares prompts on matched pairs. Add an offline audition tool and a reusable technical, listener and director review path. Preserve the distinction between unacceptable defects and personal taste.

20270101-1414 — [Attempt 073](../evals/attempts/073-audition-calibration.md) finished. Both prompts scored 12/12 on matched edits but shared an unsupported speaker description. Cost $0.184221. Replaying the six generated retakes caught the +7.21 overshoot despite both listeners accepting. All twelve single-listener controls require director review under the conservative combined policy. Working calibration flow in the local audition room, no automatic production judge or billable retry. Director labels remain pending. Verified 131 focused tests, Ruff, registry, ledger, contract inventory and methodology. Rebuilt identical 34-case HTML and checked 1360/390 playback, loop, blind reveal, critique, autosave/reload and offline export/import in isolated sessions with clean browser consoles. Keep open for held-out material and scene evaluation.

20270101 — Clarified the audition room after director feedback. Paired cases now label 1 · Original and 2 · Retake. The direction, rating question, verdict and displayed listener comments identify the retake consistently. Original provider text remains available in findings. Rebuilt both pages and compared exact case and rating keys without altering existing session files.

20270101 — Renamed the negative usability choice to Unusable in the audition, blind rating and summary. Preserved saved values. Checked both widths with an isolated offline session and verified the served page matches.

20270101 — Reduced final audition calls to Keep and Regenerate. Leaving the choice blank defers it. Earlier Review responses stay saved and count as pending. Verified both choices, summary and pending state offline on desktop and mobile. No generation or ratings changes in the live session.

20270101 — A director can fix a mistaken first rating after reading the original direction again. Show Keep or Reject. Save a correction separately from the first response and count only the latest rating in reports. Verified cancellation, editing, reload, summary, emotion and preserved critiques in isolated 390 and 1360 px sessions. All 28 session tests passed. Live session reloaded the saved ratings.

20270101 — Reviewed local director ratings and recorded calibration findings in attempt 073. Added an export in the session summary. Both browser widths exported the same ratings, notes and corrections as the saved revision. Retain a separate artistic review for restrained performances and naturalness. No inference or provider change.

20270101 — Director requested improved prompts and a fresh comparison. [Attempt 074](../evals/attempts/074-director-listening.md) predeclares paired Neon/Astra performance and intensity checks plus a Neon regression screen. Use only existing synthetic and licensed public recordings. Preserve first-round results and keep personal feedback local. No default changes.

20270101 — The acting revision matched two of three director choices for Astra and one for Neon, up from zero on both. Neon caught all eleven intentional faults across two panels but missed a valid gain edit. The local before/after comparison includes both prompts and all six playable examples. Verified the 12 audio elements, 24 explanations, prompt expansion, console and width at 390 and 1360 px. The new actors need a separate loudness baseline because simple volume alone explains all six intensity labels.

20270101 — Verified 76 unique responses and offline replay, estimated USD 0.535308. Both judges and the loudness baseline scored 6/6 on unfamiliar actors. No evidence of transfer gains. [Attempt 074](../evals/attempts/074-director-listening.md) records errors, provisional roles and the next check on new scenes with matched or misleading volume cues. Keep the director in control.

20270101 — [Attempt 075](../evals/attempts/075-blind-direction.md) expands the advisory comparison requested by the director. Use 12 new stock-voice generations on four original lines, then 24 frozen pairs × two listeners. Include eight acting directions, eight actor checks, four timing edits and four level-controlled intensity pairs. Hold the 074 revised prompt fixed. No runtime adoption, cast change or private material. Cap USD 5 across all calls. Separate blind choices, corrections and later critiques in a new room. No applicable ADR for this standalone eval.

20270101 — Built a separate blind room for attempt 075. Directors can record usability and Keep/Reject independently, save and move on, reveal rated pairs together, correct answers and export. Recreated all ordered recordings byte-for-byte from the retained stock voices and verified public clips. The original 34-case panel remains unchanged. Two intensity comparisons are level-matched and two reverse the volume cue. Reported acting preferences stay local and separate from the processing keys.

20270101 — Completed 48 listener calls plus 12 generations for estimated USD 0.4268545. Replayed all receipts offline. Neon caught all four actor swaps but rejected three same-actor readings. Astra missed two swaps. Both matched the four intensity proxies. Keep both advisory pending director judgments in the new room at http://127.0.0.1:8801/. Verified live empty session, matching served HTML, desktop and mobile rendering at 1360 and 390 px. Focused tests (150), lint, ledger, registry and contract manifest checks passed. No runtime changes.

20270101 — [Blind calibration](../evals/attempts/075-blind-direction.md#blind-director-calibration) matched all 24 local calls against both frozen listeners. Astra agreed on 18, Neon on 14. Both would have discarded three of four kept acting takes. Separate audible continuity from actual actor identity and audible degree from the measured change. Keep rejection under director control. No new inference or runtime change.

20270101 — [Attempt 076](../evals/attempts/076-iteration.md) creates and runs five quality evaluations. Signal checks on known transforms, fresh Astra and Neon judgments against local 075 perception, direction and preference, then eight fresh first-versus-selected dialogue performances. Use direct serial calls capped at USD 5, 24 stock generations, 24 Astra critiques, eight Neon selections and 48 calibration judgments. Keep private annotations local. No production adoption or cast change. Standalone listening study with no applicable ADR.

20270101 — The new 076 room on port 8802 compares eight directed lines with their system picks. All 24 files passed signal checks, including two faulty script deliveries correctly filtered by the listening model. The measurement panel scored 12/12. Verified all eight blind pairs at 390 and 1360 px with isolated answers, playback, reveal gating, export, reload, score and corrections. The live room started empty. Extended the three-clip Neon preflight within the existing token and spend reservations after a 16.95-second panel exceeded the prior two-clip guard. No requests repeated. Human preference remains unscored until the director rates the pairs.

20270101 — With fresh calls on prior blind ratings, Astra matched all source actor identities but 6/8 perceived continuities. Neon rejected all pairs. On perceived compliance Neon matched 8/8 and Astra 6/8. The direction panel has only one positive. Avoid conflating high agreement with a reliable pass decision. Add more good edits for independent follow-up. Keep roles advisory.

20270101 — All five 076 evaluation paths ran. Single-read preference matched 6/8 for Astra and 5/8 for Neon, with two versus zero false accepts. A four-star cutoff on a prior paired listening session is a development proxy. The new comparison separates acting quality, compliance and overall choice. Await blind outcome before claiming improvement. Estimated total USD 0.6719325. No provider or product defaults changed.

20270101 — [Blind iteration outcome](../evals/attempts/076-iteration.md#director-outcome) fell short at 3/8 overall wins. Verified all eight embedded WAV pairs and the rating snapshot. The three unchanged pairs were the three duplicates the director identified. All received Neither, as did one changed pair. Keep absolute rejection separate from comparative gains. Check discarded takes before attributing failures to generation or selection.

20270101 — Added a blind follow-up for the four Neither choices in revision 71. The server binds that snapshot to attempt 076 and checks the original WAV hashes and distinct audio before assigning three letters independently per scene. The director can choose one take or reject all three. Preserve initial and later decisions separately from the earlier room. No inference, production decision or new ADR. Rebuild, serve or score with `PYTHONPATH=src .venv/bin/python benchmarks/scripts/rejected_room.py` and the corresponding action `build`, `serve` or `score`. Compare alternative picks with rejected scenes after rating.

20270101 — Verified three distinct recordings per scene, playback and switching, the four choices, gated reveal, notes and export, reload after edits and preserved blind scores at 390 and 1360 px in isolated copies. Four room tests, lint and eval consistency checks passed. Served on port 8803 with a separate empty session.

20270101 — Verified [three-take follow-up](../evals/attempts/076-iteration.md#three-take-follow-up-on-four-rejected-scenes) against both rooms. Two newly preferred alternatives had passed Astra but lost the Neon ranking. Two prior picks were selected again. No all-reject choices. Preserve 3/8 as the original result. Separate acceptability from relative preference in the next study.

20270101 — Attempt 077 makes independent acceptability a permanent child evaluation of 076. Use a single-take pass covering the 24 existing performances plus four spaced repeats, followed by blind favourite selection for all eight scenes. Keep quality separate from the decision to seek a better take. Preserve original judgments, corrections and divergent responses. No applicable standalone audition ADR, paid inference or runtime change.

20270101 — [Permanent independent audition protocol](../evals/attempts/077-independent-acceptability.md) registered. Verified 24 distinct recordings plus four spaced repeats, with 28 first-pass responses and eight comparisons exercised on independent test copies at 390 and 1360 px. Tested playback, edits, gated transitions, original blind and revised scores, exports and reload with no console errors. Port 8804 started in solo mode, revision zero. Real outcomes remain pending. Prior answers remain separate.

20270101 — [077 blind results](../evals/attempts/077-independent-acceptability.md#completed-blind-review--2027-01-01) verified at completed revision 149. Seven scenes had usable takes. Both first takes and system picks covered five, with two missed alternatives and one fully rejected set. All seven favourites were independent Keeps. Astra passed five director rejections. Keep human signoff and test recognition of missing performance cues on fresh scenes. No new spend.

20270101 — [078 recognition](../evals/attempts/078-recognition.md) compares two Astra prompts against the 077 first ratings and then the original prompt against a frozen challenger on eight new scenes. The cue checklist caught one more rejected take at the expense of three usable takes. Added paired scores behind reveal and clearer final-step buttons. Keep the blind responses separate from any subsequent edits. Twelve local room and iteration tests passed.

20270101 — Both 078 prompts matched 17/24 versus 18/24 with the original. Each passed four rejected takes and rejected three usable performances. Kept the original default and tested Cues on fresh scenes as exploratory. Captured a quiet clip regression and verified a measured gain correction on original samples. All 25 targeted tests passed. Verified 128 responses, 24 distinct new WAVs and offline replay. Estimated USD 0.871380. Independent temporary rooms at 390 and 1360 px passed both phases, playback, export, reload, reveal and correction with zero browser errors. Opened a blank blind panel on port 8805. Compare both prompts against first ratings when the director finishes.

20270101 — [078 fresh blind scoring](../evals/attempts/078-recognition.md#fresh-blind-results) verified revision 136. Both prompts matched 20/24. Cues traded one false accept for one false rejection on a borderline repeat. All four favourites were retakes and the selector matched two. All four rejected sets shared one generator and voice, with no scripts shared across engines. Compare matched briefs across voices next. No runtime change or new spend.

20270101 — [079 continuity](../evals/attempts/079-continuity.md) makes perceived voice and personality persistence joint requirements for casting. Run a serial USD 5 maximum screen across configured hosted routes, with original text and preset voices. No new accounts, private voices, local models, or changes to defaults. Use 078 as motivation, not a cross-engine score. Require independent listener corroboration and record quality and continuity separately.

20270101 — 079 uses the dedicated OpenRouter speech catalog to reach additional providers with existing credentials. Both listener controls passed. The direct Mistral endpoint returned 402 and two Realtime runs stopped on inconsistent usage, with reservations retained. No duplicate requests. Added the separate OpenRouter Voxtral route. Nine offline continuity tests cover the noncompensatory gate, input freeze and future comparison runner.

20270101 — [079 results](../evals/attempts/079-continuity.md#findings) cover 15 complete generators, 120 stock readings and two listeners. Only Eleven v4 cleared both roles. Both listeners affirmed voice continuity on 25/30 roles but agreed about personality on just 12. Preserve the strict gate, keep outcomes advisory and verify with a blind crossover using the same actors under reversed direction. No production change. Estimated USD 1.386 plus USD 0.34 maximum unresolved reservations.

20270101 — [080 crossover](../evals/attempts/080-crossover.md) follows the director's request to separate casting from acting, stress longer scenes, audition later returns and calibrate judges blind. Four strongest 079 configurations with two original voices each crossed with both profiles. Freeze 16 fresh performances plus eight 079 calibration cases. Serial provider calls, USD 5 cap and no runtime activation.

20270101 — [080 crossover evidence](../evals/attempts/080-crossover.md#automated-results) preserved 64 unique fresh recordings and 48 reviews for USD 1.241552 estimated. Offline replay reproduced all judgments. Six cross-profile comparisons split. Keep human calibration separate and no default changes. The [blind room](http://127.0.0.1:8806/) has 16 fresh reels, six earlier disagreements and two consensus references. Tested complete isolated 390 and 1360 px sessions on the actual panel, including playback, reload, reveal, corrections and exports with zero console errors. Live director key verified with zero initial ratings. All 43 targeted tests, lint and evaluation contract checks passed. Review the first completed blind responses after the director finishes.

20270101 — [080 director calibration](../evals/attempts/080-crossover.md#director-calibration--2027-01-01) verified first reveal 247 and all 24 answers. All eight fresh Eleven readings earned Keep. Both Gemini rejections involved speaker continuity despite convincing acting. The joint readiness check passed eight of twelve Keeps and no rejected reels. Only four of eight reserved readings were recognized. Preserve distinct measures for character stability, direction fit and preference. Direct cross-role identity remains unverified by the director. No new inference or default changes.

20270101 — [081 emotional range](../evals/attempts/081-emotion.md) separates broad acting, subtext, vocal identity and audible delivery after 080. Compare Eleven v4 and Turbo with the runtime Flash voice under one USD 5 serial ledger. Include off-brief probes and preserve six earlier director flags without overwriting original ratings. Two-pass blind review, no runtime changes.

20270101 — [081 automated results](../evals/attempts/081-emotion.md#automated-results) registered independent broad and nuanced measures. All 39 renders and 54 reviews replayed offline for an estimated original spend of USD 1.228766. Historical flat flags remain separate. Unresolved direction and identity judgments block unattended approval. The [two-pass audition](http://127.0.0.1:8807/) opened with zero ratings in a separate Terminal. Isolated Chrome runs at 390 and 1360 px completed both passes on actual recordings, playback, reload, export, reveal and correction with no console errors. 53 targeted tests, Ruff, registry, ledger, manifest and methodology checks passed. Existing UI freshness and architecture reminders remain. Next compare original blind responses and guided ratings separately, preserving later corrections.

20270101 — [081 director calibration](../evals/attempts/081-emotion.md#director-calibration--2027-01-01) captured 33 complete blind and 33 guided responses before reveal at revision 340. Flash Kore earned nine Keeps and two provisional keeps. Both listeners approved four of ten clear direction misses. Strict scoring still accepted two Rejects and excluded ten Keeps. Preserve recognition and direction as separate diagnostics. Test prompt parity and contrasting emotional readings before any autonomous decision. No new inference or runtime changes.

20270101 — [082 paired prompt test](../evals/attempts/082-paired.md). Director confirmed credible acting and identity on 081, with direction as the failure area. Hold generators and judges fixed. Compare cues and contrasting interpretations independently on six stock presets and three fresh lines under USD 5. No default changes. ADR-003 covers performance, no dedicated room ADR. Reuse the existing audition room. Size check flagged unrelated files, no additions to large classes.

20270101 — [082 paired results](../evals/attempts/082-paired.md#automated-results) preserved 42 distinct renders and 72 judge calls for USD 1.772917 estimated. Offline replay reproduced the aggregate exactly. Prompt changes moved judges in different directions. Human calibration remains required for autonomous approval. The [blind room](http://127.0.0.1:8808/) started in an external Terminal with zero ratings. Separate 390 and 1360 px Chrome sessions completed 36+36 responses on actual recordings, original and revised reveal, private scoring, edits, export, reload and playback with clean consoles. 64 targeted tests, Ruff, manifest, ledger, registry and methodology checks passed. Existing UI freshness and architecture reminders remain. Next run director082.py against the first complete responses and inspect paired false acceptances. No defaults changed.

20270101 — [082 director calibration](../evals/attempts/082-paired.md#director-calibration--2027-01-01) verified 72 answers at guided revision 320. Detailed cues lifted direction approvals from 9 to 14 of 18. Both definite speaker misses involved George sarcasm. Joint judge approval still passed two director-confirmed misses. Overlapping labels made forced recognition unreliable across both rounds. Keep guided direction primary and allow multiple plausible interpretations in the next audition. No production changes or paid calls.

20270101 — [083 cue placement](../evals/attempts/083-placement.md) tests whether George drifts when the second acting cue moves into longer dialogue. Compare front-loaded versus split cues on both Eleven engines with Sarah as comparison. Add multiple plausible emotions, independent strengths and optional primary choice. Keep internal drift separate from reference identity. ADR-003 covers direction. No dedicated audition ADR. Size check flagged unrelated files. No runtime change.

20270101 — [083 automated results](../evals/attempts/083-placement.md#automated-results) retained 36 distinct recordings and 64 listening requests, USD 1.727361 estimated. Offline replay matched. The [blind audition](http://127.0.0.1:8809/) launched at zero revisions in a separate Terminal. Isolated real-panel Chrome sessions at 390 and 1360 px completed both passes, multi-emotion and intensity selection, primary, playback, save/reload, reveal, correction, CLI score and export with clean consoles. 83 targeted tests, Ruff, registry, ledger, manifest and methodology checks passed with existing architecture and UI freshness reminders. Next compare paired internal change ratings against reference identity and listener abstentions. No default changes.

20270102 — [083 review stopped](../evals/attempts/083-placement.md#director-stopped-review--2027-01-02) at the director's request. The script suggested sarcasm and two similar directions repeated across 32 takes. Preserve partial feedback without a human score. No more responses expected. Keep George drift unresolved and separate identity testing from expressive range and scene fit.

20270102 — [084 separate tasks](../evals/attempts/084-separated.md) follows the stopped 083 review. Three independent measures, six stock presets and nine blind cards in one pass. Fresh synthesis and judging under USD 5. No production changes. ADR-003 separates direction and performance elements. No dedicated audition ADR. Size check flagged unrelated files, no additions to large classes.

20270102 — [084 results](../evals/attempts/084-separated.md#automated-results) registered three independent tasks. All 66 recordings and 60 listening receipts replayed offline. Estimated USD 1.558232. The [nine-card audition](http://127.0.0.1:8810/) launched at zero ratings in its own Terminal. Isolated desktop and mobile Chrome sessions completed all card types with playback, autosave, reload, reveal, CLI scoring, edits, export and clean consoles. 103 targeted tests, lint, registry, ledger, manifest and methodology checks passed. Existing architecture and UI freshness reminders remain. Next inspect the original blind ratings for the selected disagreements. No runtime changes.

20270102 — [084 human review](../evals/attempts/084-separated.md#director-calibration--2027-01-02) verified all nine ratings at first reveal 27. Director strongly preferred the short, varied, one-question format. Two range disagreements split one each. Neon matched all three direction approvals. Both listeners matched both decisive speaker judgments. Zero human direction rejections leaves false acceptances untested here. Retain this format for fresh close misses and joint approvals. No additional generation or runtime changes.

20270102 — [085 controlled direction misses](../evals/attempts/085-misses.md) uses a new single-pass 3/4/2 sample, independent briefs and same-register identity controls. Keep 084 isolated. USD 5 maximum serial. ADR-003 covers performance goals, no dedicated audition ADR. No runtime changes or edits to large classes.

20270102 — [085 results](../evals/attempts/085-misses.md#automated-results) retained 84 unique performances and 72 verified reviews with two transient 503 failures recovered by identical retries. Successful usage USD 1.920951 estimated. Offline replay matched. [Nine-card audition](http://127.0.0.1:8811/) started at zero ratings in an external Terminal. Isolated 390 and 1360 px Chrome sessions passed all nine cards, blind export, autosave, reload, reveal, score and edits with clean consoles. 106 targeted tests, lint, registry, ledger, manifest and methodology checks passed with existing UI and architecture reminders. Next compare first blind responses with both intended and alternative briefs. No default changes.

20270102 — [085 director calibration](../evals/attempts/085-misses.md#director-calibration--2027-01-02) verified nine pre-reveal ratings at revision 57. Preserve neutral dialogue and audience-specific direction for future comparisons. Both judges matched three decisive direction answers. The cup scene exposed a possible audience mismatch despite joint approval. Daniel sounded like different actors despite the same preset. Keep the two uncertain judgments separate. No new inference or defaults.

20270102 — 086 audience recognition. The 085 cup scene raised a relationship question despite plausible emotional delivery. No dedicated audition ADR applies. Isolate listener identity on neutral dialogue before full table read testing. Hold wording, preset and moderate sadness fixed within each quartet. Daniel v4, Sarah Turbo, Kore Flash TTS, one quartet each. Astra and Neon medium independently hear 12 isolated files each, no actor instructions. Freeze joint recognition, per-judge matches, uncertainty and disagreement as diagnostics only. Preselect nine before scoring by omitting child, friend, employee from successive quartets. No claim about relative generator quality (voice and script confounded). Serial USD 5 ledger, no semantic retries, at most one replacement per transient audio 503 with original reservation retained. Separate director perception from intent. New small scripts only, existing large app files unaffected.

20270102 — [086](../evals/attempts/086-audience.md) preserved 12 recordings and 24 reviews. 23 abstentions, one differing interpretation, no autonomous decision. Independent nine-card session on 8812 awaiting blind feedback. Full receipt and offline replay agree. 27 targeted tests passed. Temporary real-clip browser check at 1360 and 390 verified playback, saving and reveal without console errors. [Author guidance](../evals/voice-performance.md) linked from eval README and creation runbook distinguishes appropriate restraint from a failure of dramatic range. Next compare each decisive director response to both listeners and the intended audience separately.

20270102 — 087 repeats audience recognition after the director identified wording bias in 086. Mark 086 golden-wrong for isolating delivery. Preserve three partial ratings separately. Same three voice/script slots, four addressees, moderate sadness, Astra and Neon medium, one isolated call each, no semantic retries, 12 new renders and 24 judgments under USD 5 serial ledger. Two independent text-only reviewers screened the replacements before generation. Keep the nine-card rule and shuffle anew. No new UX or architecture decision. Retain the 086 replay.

20270102 — [087 results](../evals/attempts/087-audience.md). Two local transcripts agree on 9/12 intact scripts. Excluded three duplicated readings from human review independently of listener votes. Preserved all 24 calls. On intact audio Astra recovered 2/9 with six abstentions and Neon abstained nine times. Cause ambiguous until director feedback. Full replay, 30 targeted tests, desktop/mobile temporary-session playback, saving and reveal, eval and methodology checks passed. New blind room on 8813. Compare decisive ratings separately, watch for line effects and uneven audience representation.

20270102-1157 — [087 director calibration](../evals/attempts/087-audience.md#director-calibration--2027-01-02) recorded all nine blind responses. Director recovered 6/9 intended audiences. Astra matched two, differed once and abstained six times. Neon abstained on all nine. Next isolate willingness to choose from perceptual ability.

20270102 — 088 predeclared prompt comparison for audio-audience-recognition. 087 produced 15 abstentions in 18 intact reviews. Rerun the same nine WAV hashes against director revision 17 using Astra and Neon medium, 4096 output tokens, original, forced and four integer percentage prompts. One fresh request per cell (54), independently locked serial arm ledgers capped at USD 1.65 each. First pair qualifies transport per arm. No semantic retries. One identical replacement per explicit transient audio_processing_unavailable 503 retaining failed reservation. Compare exact matches, coverage, disagreement, direction recovery and probability mass/Brier (uniform 0.75), treat tied maxima as unresolved. Diagnostic only. Preserve failed contracts. No defaults. No specific ADR governs this custom audio prompt comparison. No large app files affected.

20270102 — [088](../evals/attempts/088-audience-prompts.md) completed and replayed 54/54 reviews, estimated USD 0.786. Forced choice matched the director 5/9 for both judges, one above always guessing parent. Identical forced decisions missed the same four. Keep advisory. Ten focused tests, Ruff, registry, ledger, manifest and methodology checks passed.

20270102 — 089 predeclared. 088's forced judges both guessed parent seven times under uniform sadness. Cross neutral conversational, moderate sadness and warm cheerfulness with all four audiences on fresh Kore renders of the screened door line. Preserve both blind prompts, with a separate brief-aware check for words, artifacts and plausible direction. No approval gate based on listener guess. 12 fresh renders, 72 isolated listens at medium. USD 1.10 synthesis and six independent serial listener ledgers of 0.65 each. 5 USD total maximum. First response per lane qualifies transport. One identical replacement for explicit audio-processing 503 without verdict retaining original exposure. No semantic retries. Screen transcripts locally, exclude clear technical or dialogue faults from audition, choose three per context with balanced listeners independent of guesses and acting advice. No dedicated ADR governs this trial. Existing large app files untouched.

20270102 — [089](../evals/attempts/089-contexts.md) ran 12 performances and 72 reviews under USD 0.90. Both blind methods retained. Isolated plausibility, script and technical checks. Excluded one ambiguous opening article. Full receipt replay, 15 focused tests, Ruff, registry and methodology checks passed. Real nine-card playback, saving and reveal verified in a separate session at 390 and 1360 px with no console errors. Await director comparison on port 8814.

20270102 — [089 blind ratings](../evals/attempts/089-contexts.md#director-calibration--2027-01-02) preserved at revision 18. Both judges matched 5/9 under both approaches. Emotional context exposed shared guessing patterns. No automatic gate or new inference. Next measure detection of clear violations while retaining plausible alternatives.

20270102 — 090 predeclared permanent acting-plausibility calibration. 089's unanimous guided approvals provided no rejection evidence. Reuse its quality prompt, two judges, independent one-WAV medium reviews. Nine new neutral lines with three stock Flash TTS voices. Each scene receives a credible variation, a boundary challenge and an opposing or flat cue. Assignment is not ground truth. 27 renders and 54 reviews. Three synthesis and six listening processes each independently locked and capped at USD 0.55, total USD 4.95. First result qualifies each lane. No semantic retries. One identical replacement for transient 503 without verdict, original exposure retained. Exclude transcript or technical concerns before picking one per scene and three per cue type. Favor disagreements then diversity of judge decisions with deterministic tie breaking. Preserve blind director calibration, separate actors from listeners and word/technical defects. No runtime change. No specific audition ADR applies. Existing large product files unaffected.

20270102 — [090](../evals/attempts/090-plausibility.md) verified 27 takes and 54 reviews, USD 0.567387. Two local transcripts plus five medium.en checks and separate technical and word checks yielded 21 eligible clips. Six disagreements in nine selected readings. Room on 8815 verified with real clips in a separate desktop/mobile session, playback, save and reveal, no console errors. 23 targeted tests passed. Await blind director answers before assessing false approvals.

20270102 — [090 blind calibration](../evals/attempts/090-plausibility.md#director-calibration--2027-01-02) saved revision 82 and verified the seven decisive answers. Neon matched five, passing one of four director rejections. Astra matched four, passing three. Keep both Unsure separate. No new model calls or defaults. Confirm with an unselected panel.

20270102 — Director approved baseline freeze and completion. Preserve 072–090 evidence, keep generated takes behind WAV validation, independent text-blind transcription and guided Neon word/technical/acting review. A clear word or signal fault blocks publication. Plausible alternatives and uncertainty remain reviewable. Permit one extra generation only by explicit consent with bounded provider requests. Keep recorded audio local. Persist evidence on immutable takes. Compare prior selected same-line retakes when available. New small schema and focused service files. Validate privacy, failure paths, restoration and cast pairing via tests, real service and desktop/mobile walkthrough. ADR-002/003 and the earlier plan still apply. No app god-object additions. Story 244 follows landing.

20270102 — [Freeze and replay](../evals/audio-baselines.md) covers 19 evaluations, 121 rows and 716 hashed files. All paths in the index, six offline replays and unchanged hashes verified. Refer to linked 072–090 investigations for model-wrong, golden-wrong and ambiguous cases. Resolved wording confounds with screened material. Remaining misses are non-runtime-blocking for assisted audition, blocking for autonomous creative approval. Preserve separate casting, technical, transcript and acting evidence. No additional scored run.

20270102 — Mariner isolated project, timeline v6, scene_004 v2. Compared Charon and Fenrir on the same Mariner line, holding Kore's selected Rose take fixed. Cast v4 → v6 → restored v7 verified exact selection IDs. Cast v10 hands five independent source-bound takes (elements 18/20/22/24/26) to 244, including both questions. Six live Flash TTS readings passed local signal checks, blind transcription and guided Neon review. These are functional examples, not evidence of sustained identity or autonomous approval. No uploads of recordings, no video conditioning or clones. An unrelated malformed media validation previously stopped project load. Read-only health projection now flags the two affected records for review with immutable source data. Project, artifacts and detail routes verified.

20270102 — Close now. 306 affected unit tests passed. Full make test-unit returned 2843 passes and the four previously documented failures from Stories 241–243 (video render bytes, provider method size, frozen video provider bytes and dataset quarantine). Unchanged video paths, non-blocking here. Ruff, make check-evals including regenerated v41, UI lint, tsc -b and production build passed with the existing chunk warning. Playwright on the normal Mariner API at 1360 and 390 px checked the elevator read and cast controls, no overflow or console errors (local output/story199-evidence). Checked tenets against local-only recording permission, isolated schema ownership, provider-independent provenance, shared project and script views, versioned evidence and bounded spend. The Ideal covers creative choice and spec covers implementation. Keep casting separate from final mixing and transfer. Marked Done. Next, land and exercise 244 against the same cast.
