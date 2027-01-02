# 078 · Recognizing missed direction

2027-01-01 · GPT-6 Codex · audio-independent-acceptability · Stories 199 and 244

A finished directed film remains the ultimate test. On 077 Astra passed five rejected takes, with 18/24 agreements. Test two prompt changes on the exact same recordings against the original 076 receipts and 077 first ratings at revision 149. Hold gpt-6.3-astra, schema and scoring fixed. Compare positive evidence for each cue and a competing interpretation. Prefer fewer false accepts subject to at least 18 matches and at most three false rejections, then more matches, fewer abstentions, earlier arm. Include baseline. If neither qualifies as an improvement, test the strongest challenger as exploratory. No runtime adoption. No applicable audition ADR.

Freeze before new generation. Use eight new scenes, three takes each, same stock engines, selected prompt for feedback, Neon ranking. Run the original critic on identical audio for a paired comparison. Score first solo responses before considering favourites. Aim for fewer false accepts without losing total agreement. Keep abstentions separate. Private data stays local. Maximum 128 serial calls and USD 5 total, no automatic retries. No scorer changes.

## Reproduction

Use the same checkout with local receipts, revision 149 and the private panel keys. The two stage commands replay offline by default. The live run used the project provider wrapper and explicit `--live`. All calls share one reservation directory. Original calibration judgments come from frozen 076 receipts. One outcome per prompt and clip cannot isolate stochastic variation. Only the challenger supplies fresh retake notes, so the paired comparison tests judging the same performances, not two independent generation policies. No private ratings or notes are included in prompts.

```sh
export PYTHONPATH=src
.venv/bin/python benchmarks/scripts/recognition078.py calibrate
.venv/bin/python benchmarks/scripts/recognition078.py fresh
.venv/bin/python benchmarks/scripts/solo_room.py build --panel 078
.venv/bin/python benchmarks/scripts/solo_room.py serve --panel 078
# After reveal
.venv/bin/python benchmarks/scripts/solo_room.py score --panel 078
```

The original prompt, cue checklist and competing interpretation share the [frozen text](../../../benchmarks/fixtures/recognition078.json), response schema and exact director brief. The fixture lists each prompt separately. Candidate ratings never enter the recognition decision. Repeat presentations are excluded from the primary score.

## Calibration evidence

[Verified reviews](../../../benchmarks/results/recognition078.json) · mean seconds per call and estimated USD for 24 reviews. Baseline cost was incurred in 076.

| Prompt | Agreement | False accepts | False rejects | Unsure | Seconds | USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 18/24 | 5 | 0 | 1 | 3.76 | 0.139512 |
| Cues | 17/24 | 4 | 3 | 0 | 5.09 | 0.194040 |
| Contrast | 17/24 | 4 | 3 | 0 | 4.37 | 0.177456 |

Both revisions identified the flat first window reading. Both still passed glass 3, window 2, confidence 1 and whale 1. They described plausible details such as a hesitation or a drop in pitch and inferred the intended emotion. The director judged those cues insufficient. **Model-wrong relative to the director's decisions**, with ambiguity about whether the acoustic observations themselves are accurate. Cues also rejected usable porch 1, window 3 and table 1. Contrast rejected usable porch 2 and table 1 and 3. Original abstention on porch 2 remains ambiguous. No evidence of a golden mapping error. Treat the disagreements as runtime-blocking for autonomous approval and non-runtime-blocking for assisted review.

Neither qualified. The predeclared tiebreaker advances Cues only for exploratory testing. Both alternatives are slower and cost more. No change to defaults. Test fresh agreement before further tuning. Do not interpret a narrative about what the speaker intended as independent proof of an audible performance.

## Fresh panel

Eight original [briefs](../../../benchmarks/fixtures/iteration078.json), 24 distinct stock performances and a [hash-bound panel](../../../benchmarks/fixtures/solo078.json). Both prompts saw identical audio. Individual judgments and ranking are private to the evaluation until reveal. The [full report](../../../benchmarks/results/iteration078.json) contains spoilers. Human results below.

All 128 new requests verified. Estimated USD 0.871380 including 0.371496 in calibration, 0.069783 generation, 0.193280 Cues, 0.139912 original and 0.096909 Neon. Mean fresh call durations were 2.11, 4.68, 3.52 and 10.17 seconds respectively. Offline replay verified the frozen records. One local playback gain correction required a resume with existing receipts. No duplicated requests. The original tolerance and take were retained. All 24 signals passed WAV checks.

## Fresh blind results

[Aggregate evidence](../../../benchmarks/results/solo078-blind.json) from completed private revision 136 before reveal. Replay with the 078 manifest, media and report, then call `solo_room.scored` with that saved session. Keep the first scheduled response, including Try as usable. All 28 individual answers and eight comparisons were complete. Offline scoring incurred no further spend.

| Astra prompt | Agreement | False accepts | False rejects | Unsure |
| --- | ---: | ---: | ---: | ---: |
| Original | 20/24 | 2 | 2 | 0 |
| Cues | 20/24 | 1 | 3 | 0 |

- **Model-wrong against first decisions.** Both passed keys 2 and rejected typo 1 and finish 2. Both caught the off-script commentary on keys 3. Only puppy 2 and 3 changed. Cues rejected both, correcting the false accept on puppy 3 and losing a Try on puppy 2. Three of four repeat decisions held. Puppy 2 stayed at 3/5 and crossed from Try to Reject, so the latter mismatch is **ambiguous across presentations**. No golden mapping problem found. No reliable prompt win. Autonomous approval remains blocked.
- **Selection.** First takes earned five Keeps, two Tries and one Reject. System choices earned three Keeps, three Tries and two Rejects. Keys and finish had usable alternatives. On finish Astra rejected all three and the selector still returned a fallback. Treat an all-rejected set as a failed audition for signoff. Four favourites were all Keeps and all retakes (one second and three third takes). Two matched the system. On the other two the system selected a Keep and a Try. These preference differences are non-runtime-blocking for assisted review.
- **Ambiguous across tasks.** All eight scenes had a solo Keep or Try. The director later rejected four complete sets (keys, river, puppy, finish). Those 12 recordings had one Keep, five Tries and six Rejects. Preserve the absolute and comparative outcomes separately. A usable fallback does not establish willingness to stop.
- **Generator confound.** All four chosen sets were Gemini 3.8 Flash TTS with Kore (11 Keeps and one Try). All four rejected sets were GPT-Audio 1.5 with Alloy (one Keep, five Tries and six Rejects). Scripts, voices and engines varied together. Run both engines on identical briefs with multiple voices and balanced assignment before drawing a provider conclusion. Only Cues directed the retakes.
