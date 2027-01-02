# 084 · Range, scene fit and speaker continuity

2 January 2027, Codex GPT-6, 199 and 244. 083 showed that hearing sarcasm in words does not isolate delivery. Split the tasks and keep separate evidence. Catalog refresh confirmed the same Astra and Neon judges, Eleven v4 and Turbo via OpenRouter with Sarah and George, and Gemini Flash 3.8 TTS via Google with Kore and Puck. Shared family bias for Neon on Flash. Native cue formats differ. Use original text and stock voices only. No private reviews sent. Serial shared USD 5 ceiling, 66 syntheses and 60 judge requests, no automatic retries. Preserve receipts and replay offline. No adoption or runtime changes.

- Range. Each voice reads one neutral script six ways. Rotate scripts across presets. Judges hear no target. Record all plausible emotions and strengths. Both must include the intended emotion for recognition. Track requested intensity separately and require both for full success. Report extra labels to reveal over-selection.
- Direction. Three new scenes per preset. Judge the director's actual brief including intended listener and change over time. Allow context to carry meaning. No isolated emotion test here. Both judges must accept fit. Track dialogue integrity separately.
- Continuity. Two new performances per voice across different texts and affect. Compare each opening against its own and a different stock voice's later scene within the engine. No emotion or direction votes. Report stable preset and switched control outcomes separately. Same preset is provenance, not proof of perceptual identity.
- Human review. Exactly three cards per task. Allocate different scripts and targets, distinct recordings, broad preset coverage, matched and switched pairs. Include listener disagreements and consensus where available. Prioritize opposite definite votes, then abstention splits or differing readings. Randomize display, conceal targets on range and speaker provenance on continuity. One question per card. Human sample is deliberately enriched and cannot estimate population scores.

## Automated results

Both listeners must agree for credit. Separate denominators apply to matched and switched pairs. Exact intensity includes recognition. No combined score across these tasks.

| Task | Engine | Counts |
|---|---|---|
| range | elevenlabs/eleven-v4 | recognized 8/12, intensity 3/12, joint 3/12 |
| range | elevenlabs/eleven-v4-turbo | recognized 6/12, intensity 3/12, joint 3/12 |
| range | gemini-3.8-flash-tts | recognized 10/12, intensity 2/12, joint 2/12 |
| direction | elevenlabs/eleven-v4 | fit 5/6, integrity 6/6, joint 5/6 |
| direction | elevenlabs/eleven-v4-turbo | fit 5/6, integrity 6/6, joint 5/6 |
| direction | gemini-3.8-flash-tts | fit 4/6, integrity 6/6, joint 4/6 |
| continuity | elevenlabs/eleven-v4 | same 2/2, switch 2/2, joint 4/4 |
| continuity | elevenlabs/eleven-v4-turbo | same 2/2, switch 2/2, joint 4/4 |
| continuity | gemini-3.8-flash-tts | same 1/2, switch 2/2, joint 3/4 |

[Raw reviews](../../../benchmarks/results/perform084.json) and [aggregate](../../../benchmarks/results/perform084-scores.json). USD 0.466018 synthesis plus USD 1.092214 listening, estimated USD 1.558232 total. Router billing and token estimates.

## Findings before human calibration

- **Ambiguous range misses.** Both judges included the intended emotion on 24/36 but agreed on its requested strength on only 8/36. Multiple labels can inflate inclusion rates. For instance one listener heard irritation plus subtle anger in George's v4 angry line while the other heard delight and warmth. Keep intensity, label overlap and extra labels visible. The neutral scripts rotate by preset so these totals cannot establish provider superiority.
- **Ambiguous direction misses.** All 18 passed dialogue integrity. Three judgments split over scene fit and both listeners rejected one take. Examples include whether a restrained breath and chuckle fulfil a joyful ending and whether a vocal lift spoils the instructed deadpan. No text-only sarcasm recognition score. Attribute disagreements only after director review.
- **Ambiguous speaker mismatch.** Both listeners perceived a different speaker on Flash Kore's returning line despite identical stock identity. This fails the intended audience experience provisionally. The switch controls passed, though these are relatively easy contrasts between different stock voices. No golden assignment errors found. Automatic approval remains runtime-blocking. Non-runtime-blocking for assisted auditions.
- **Sampling.** After inspecting the initial shortlist, refined the tie breaks to avoid similar delivery, include a positive reading, a strongly expressed example, the anomalous continuity result and George coverage. This affects only human review. Three unique range texts, all three direction scenes and all three continuity scripts. Two range inclusion disagreements, two opposing scene-fit votes and five agreements on the selection criterion. Twelve distinct recordings, all six presets, order randomized within each task. No extrapolation from this sample.

## Reproduction

With `PYTHONPATH=src .venv/bin/python`, run `benchmarks/scripts/score084.py --task range`, `--task direction` or `--task continuity`. They share pinned evidence and independently report each denominator. Full offline replay with local receipts uses `perform084.py` followed by `listen084.py` in that script directory. For fresh work freeze a new cohort, refresh catalogs and verify the budget before using the provider wrapper for generation with `--live`, receipt retrieval with `--billing`, then listening with `--live`. Never overwrite the original panel.

Use `room084.py build`, `serve --port 8810`, `check` and `score` in the same directory. Original blind answers and subsequent edits remain separate. Keep private assignment, notes and revisions local. Review the enriched cases individually.

## Director calibration · 2027-01-02

Verified all nine answers at first reveal revision 27. The [separate aggregate](../../../benchmarks/results/perform084-director.json) excludes ordering and private notes. No new inference. The director found one short pass with varied material and one question per card substantially easier and would review more in that format. Retain it. The enriched sample resolves four specific disputes. It cannot rank judges or estimate reliability across future scripts.

- **Range.** On the requested emotion only, the director heard moderate sadness as Astra did, and heard flat delivery on the nervous take as Neon did. Both listeners heard moderate delight where the director heard strong delight. These are model-wrong relative to this director on the omitted or added target and the two delight strength votes. Additional interpretations remain ambiguous. Avoid treating every alternative label as a failure.
- **Direction.** All three fit. Both judges accepted the phone scene. Astra's rejections of the straight joke and orchestra announcement were model-wrong relative to the director. Neon matched all three, but a judge that always says yes would also match all three. The director supplied no negative direction labels here.
- **Continuity.** Both listeners matched both decisive judgments. George sounded consistent in the tested Turbo pair. The deliberate swap sounded different. Kore's same-preset pair remains ambiguous because the director was unsure while both judges heard different actors. The George pair does not resolve cue placement.
- **Decision.** No golden mapping errors. Keep human review for casting. Automatic approval remains runtime-blocking. No need to exhaust these scripts. Next use fresh dialogue in a short single pass, with a mix of plausible close misses, off-brief alternatives and successes. Include a random subset of joint approvals. Freeze votes first and use the director's labels to establish misses. Keep challenge cases separate from estimates of routine performance.
