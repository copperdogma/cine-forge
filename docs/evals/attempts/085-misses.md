# 085 · Deliberate misses and independent approvals

2 January 2027 · Codex GPT-6 · 199 and 244. Run emotional range, directorial adherence and speaker continuity on newly written lines. The 084 director accepted all three scene cards, leaving no local estimate of missed rejections. Keep the same one-question format. Catalog checks confirm Astra and Neon, both Eleven routes and stock presets, and Gemini Flash TTS. Google judges its own family on Flash. No private ratings sent. Maximum 84 unique syntheses and 72 serial listening calls, USD 5 shared ledger, stop at budget or invalid receipt. No automatic retries.

Use six neutral-text range readings per preset and a fresh same-register pair per engine (George/Daniel, Sarah/Alice, Kore/Aoede). Balance six scenes so each voice receives three intended and three alternative performances, each script balanced within each engine. Expose only intended briefs to listeners. Require joint acceptance and clean dialogue on intended jobs. Report joint rejection and false-accept risks on alternate jobs separately. These are challenges, not ground truth about what was actually performed. Report uncertainty. Reuse 084 blind and guided prompts. No defaults from proxy scores.

Select three distinct range scripts and contrasting tones, four distinct direction scenes (two deliberate mismatches and two intended takes with both judges approving), and two pairs on different scripts with one switch and one same preset. Favor disagreements on the challenges, varied voices and effects. Keep assignments hidden until reveal. Sample is enriched, not a population estimate.

## Transport amendment before resuming

After 42 completed reviews, Astra review21 returned HTTP 503 audio_processing_unavailable and explicitly requested a retry. No verdict. Preserve the failed receipt under failed-503-gpt-6.3-astra-review21.json in the same ledger with its full USD 0.196608 reservation. Allow one manually supervised identical replacement for that exact failed call only, up to 73 transport attempts for the same 72 responses under the unchanged USD 5 ceiling. No scoring or replacement of valid responses. Stop on further failure.

Review21 succeeded on identical replacement. Stopped again at review25 after 50 successful responses. This is a different request with the same transient 503 and explicit provider retry instruction. Following the [provider's guidance on temporary overload](https://developers.openai.com/api/docs/guides/agents-api/errors) and the successful local replacement, apply a one-retry limit per affected request after a delay, only on 503 audio_processing_unavailable with no verdict. Limit to four replacements total within the shared USD 5 budget, preserve original exposure and hash-compare replacements. The earlier transport stop interrupted the run for review. No semantic retries.

## Automated results

Both listeners must agree to earn credit. Alternate prompts are outside the intended direction denominator. Intensity requires hearing the target label at the requested strength. No overall ranking across tasks.

| Task | Engine | Counts |
|---|---|---|
| range | elevenlabs/eleven-v4 | recognized 8/12, intensity 1/12, joint 1/12 |
| range | elevenlabs/eleven-v4-turbo | recognized 9/12, intensity 2/12, joint 2/12 |
| range | gemini-3.8-flash-tts | recognized 8/12, intensity 2/12, joint 2/12 |
| direction | elevenlabs/eleven-v4 | fit 5/6, integrity 6/6, joint 5/6 / alternate approvals 1/6 and rejections 4/6 |
| direction | elevenlabs/eleven-v4-turbo | fit 5/6, integrity 6/6, joint 5/6 / alternate approvals 0/6 and rejections 4/6 |
| direction | gemini-3.8-flash-tts | fit 4/6, integrity 5/6, joint 3/6 / alternate approvals 1/6 and rejections 4/6 |
| continuity | elevenlabs/eleven-v4 | same 1/2, switch 0/2, joint 1/4 |
| continuity | elevenlabs/eleven-v4-turbo | same 1/2, switch 2/2, joint 3/4 |
| continuity | gemini-3.8-flash-tts | same 2/2, switch 0/2, joint 2/4 |

[Individual evidence](../../../benchmarks/results/perform085.json) and [totals](../../../benchmarks/results/perform085-scores.json). USD 0.583192 synthesis plus USD 1.337759 listening, estimated USD 1.920951 total. Router billing and token estimates.

## Interpretation before director review

All 72 votes verified. The two HTTP 503 replacements have identical request hashes to the failed calls. No double scoring. USD 1.920951 estimated successful usage plus USD 0.393216 retained exposure on unsuccessful transports. Both failures lacked reported usage. The total recorded reservation including conservative synthesis estimates was USD 2.324247.

- **Ambiguous direction.** Both judges approved 2/18 alternate jobs and rejected 12/18. The others lack consensus. On the cup scene both listeners heard tenderness despite a deliberately accusatory instruction. On the platform scene both described amusement at the wrong moment. A changed instruction alone cannot label either take. Among intended jobs 14/18 passed scene fit and 13/18 passed both checks. Use the director's blind responses for false acceptance labels.
- **Ambiguous range.** Both included the requested feeling on 25/36 and matched intensity on 5/36. Some readings invite another interpretation. For example the two judges differed on whether subtle nerves were audible or the read was simply flat. No known assignment errors.
- **Continuity.** Jointly correct on preset provenance for 4/6 stable and 2/6 switched pairs. Model-wrong relative to assigned identity on decisive contrary votes, including Aoede vs Kore. Both described similar breathiness and resonance. Perceived continuity and unsure verdicts remain ambiguous. Selecting comparable registers raises difficulty and limits comparison to 084. Keep unattended identity and direction approval runtime-blocking. Assisted auditions are non-runtime-blocking. No production changes.
- **Sample.** Three new neutral scripts, four director situations and two separate comparisons. Two intended approvals and two alternate briefs with contrasting consensus responses. The curated subset is diagnostic only. A disagreement or apparent false acceptance can motivate an experiment but cannot estimate the normal frequency of errors.

## Replay

Use `PYTHONPATH=src .venv/bin/python` with scripts in `benchmarks/scripts/`. Run `score085.py` for all three scores from the frozen dataset. Full local receipt replay runs `perform085.py` then `listen085.py` without live flags. Fresh cohorts require new paths, budget and access verification before enabling live generation, retrieving router billing and judging via the provider environment wrapper. Use `room085.py build`, `room085.py serve --port 8811`, `room085.py check` and `room085.py score`. Preserve local blind order, notes and first reveal. Read the actual alternate acting cues only after finishing the blind review.

## Director calibration · 2027-01-02

All nine answers saved at blind revision 57 before reveal. The [calibration record](../../../benchmarks/results/perform085-director.json) ties structured ratings to eleven audio digests. Keep notes and random order local. No new inference. The director endorsed neutral, playable text and briefs that specify who is being addressed. Retain this set for comparisons across generations of models.

- **Direction.** Both judges matched all three decisive answers. The director approved the garden discovery and the welcome turning threatening, and rejected the station message. The deliberately cheerful station cue produced audible amusement. The director heard it earlier than the judges did. A correct verdict can still have a weak explanation.
- **Ambiguous.** Both judges accepted the broken-cup take. The director was unsure whether the request sounded reassuring to a frightened child or like a complaint to an adult. Generation asked for blame as a deliberate counter-direction. There is no definitive human rejection here. Keep the uncertainty even though the original instruction is known. Compare with the successful garden reading to test sensitivity to the addressee.
- **Range.** The director heard moderate delight and sadness where the prompt asked for strong emotion, and disappointment where subtle nervousness was requested. Both judges agreed on moderate delight. Only Astra matched moderate sadness. Neither included the director's reading of disappointment on the nervous take. These target discrepancies are model-wrong relative to this director. Extra labels remain ambiguous. All three strength targets missed, with a deliberately selected denominator.
- **Continuity.** On the Daniel pair the director and Astra heard different actors despite a shared preset. Neon was model-wrong against that perceptual rating. On the Aoede/Kore switch both judges heard one actor, model-wrong against source identity. The director was unsure. Leave perception unresolved. Keep synthesis provenance and listener perception separate.
- **Decision.** No golden mapping error. Do not rank judges on a selected panel or treat abstentions as failures. Keep automatic approval blocked, assisted review available. For a future comparison reuse the exact recordings to test new listeners, then independently render the same scripts and briefs to test new actors. Score fresh recordings with fresh labels. A useful extension holds the words and sadness fixed and changes only the intended listener between a frightened child and an adult. Test perceived audience blind before revealing the brief.
