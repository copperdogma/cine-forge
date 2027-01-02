# 075 · Can a judge distinguish acting choices from faults?

1 January 2027 · Stories 199 and 244 · advisory only

Before inference, use the same native endpoints, prices and revised listener instructions as 074. Compare gemini-4-neon and gpt-6.3-astra medium 4096 with identical ordered recordings, alternate first judge, standard serial requests. No extra attempts or model substitution. Stop on receipt failure or exhaustion of the shared USD 5 budget. Up to 12 stock generations via the 072 harness and 48 judgments. Fresh public CREMA-D recordings and invented lines only. No notes, key, source IDs or scores sent to judges. Freeze actual hashes before judging. Raw receipts and reservations in output/evals/audio075. No ADR applies.

- Eight fresh acting comparisons on four lines. Pair a neutral reading with two independent degrees of the same emotion, with a common restrained brief. Two lines each via Flash TTS and GPT-Audio 1.5. Same-provider bias is possible. Generation instructions do not determine correctness. Compare with blind Keep/Reject and decisive usability separately when available.
- Eight actor comparisons. Four same and four changed actors across contrasting delivery. Require zero swaps accepted, at most one same actor rejected and no abstentions for a promising advisory result.
- Four timing comparisons. Two deliberately disrupted rhythms and two intact. Require all four decisions. Treat the processing key as provisional for naturalness.
- Four new actor intensity comparisons. Use large independent voice-only differences on the original recordings. Match levels or make the less intense take louder. Require all four against this proxy and compare with simple loudness. Recheck perceived intensity with the director because editing can change the answer.
- Review all explanations separately. Report each axis and per-call usage estimates and latency. No pooled promotion. No further tuning on this panel. Keep acting results blind during rating. Earlier baselines use different material.

## Source and measurement checks

[Panel](../../../benchmarks/fixtures/listening075.json) · [Source hashes and votes](../../../benchmarks/fixtures/sources075.json) · [Replay and blind review](../audio-understanding.md#blind-direction-room)

The public recordings are from [Cao et al., CREMA-D](https://doi.org/10.1109/TAFFC.2014.2336244), [pinned edition](https://github.com/CheyneyComputerScience/CREMA-D/tree/1658cd342dff90010aa843eaeebd53610a08b1dc), [ODbL](https://opendatacommons.org/licenses/odbl/1-0/) and [DbCL](https://opendatacommons.org/licenses/dbcl/1-0/). MP3 bytes were verified against the Git LFS pointers. Twenty new actors. One source failed decoding checks before the freeze and was replaced. Eleven different new sentences across actor and timing probes. The intensity pairs reuse the earlier sentence with fresh actors because those clips have explicit degree variants. All four contrasts involve anger. Original mean voice-only intensity differences exceed 17 points on both reported scales, with 7–10 votes per clip. The original emotion vote was a majority, sometimes only 5/9. These are provisional labels for the processed clips.

FFmpeg integrated loudness measured −26 LUFS on both clips of 22 pairs. Two intensity pairs invert the cue by 5 LU. A quieter-is-less rule yields two abstentions and two wrong answers on that axis. The timing pairs target the same 1.06× overall speed in both conditions. Two use 1.30× speech plus two gaps. Playback confirmed the interruptions and checked generated dialogue. Each generated line has a shared reference and two performances. The pairs are correlated. Matching recorded level does not remove vocal effort or all intensity cues.

The 12 synthetic sources are retained for replay. All audio hashes reproduced in a clean rebuild. Generation used stock voices Kore and Alloy. As in 072, stateless Google synthesis returned no interaction ID on six requests. Those fields remain null. The preliminary metadata reader stopped before judging when it required an ID for those stored generations. Verified completed responses, model names, request text, voice, audio and usage offline. No synthesis was repeated. This limits generator provenance. Both listeners still require unique response IDs on every call.

## Evidence review after inference

These IDs are fixture identifiers. The blind room randomizes the order separately.

- **Model-wrong, identity.** Neon rejected the same actor in take-08, take-11 and take-17. The original actors were 1058, 1029 and 1074 in both halves respectively. It treated differences in brightness and resonance as evidence of a swap. Astra accepted actual changes in take-06 (1054 to 1003) and take-20 (1008 to 1002), attributing the differences to changed delivery. All four actual swaps were rejected by Neon, but it also rejected three of four genuine continuations. Astra kept all four continuations. Both failed the identity gate. Neither pattern justifies trusting explanations about vowel shape alone.
- **Model-wrong, speed.** Neon described no change on take-03 and take-07. Both were accelerated by 1.06× with no added gaps. Treat quantity as measurable and review naturalness separately. On take-12 both judges caught the gaps. The interruption in “slick” is within the word on playback. Do not treat loose descriptions as precise edit points.
- **Ambiguous, generated acting.** A forceful direction can produce a restrained read and vice versa. On take-13 the judges disagree about whether the ending is excessive. The reported false start is uncertain on playback. On take-16 the voice sounds different despite a fixed voice selection. On take-05 the sigh is clear. These examples support independent judgments on voice continuity, degree and artifacts. No acting labels inferred from prompts, judges or this review.
- Both rejected the two interrupted timing edits, including take-24. Both agreed with all four intensity proxies despite the two misleading and two matched level comparisons. No demonstrated golden errors. These four pronounced anger contrasts cannot establish that a listener understands subtle emotions.
- All discrepancies are **runtime-blocking** for autonomous casting or rejection and **non-runtime-blocking** for director-assisted listening. Keep both models advisory. Before interpreting the high reject rate on synthetic acting, compare with original blind decisions and corrected choices separately. Check each reason against the recording.

## Results

[Verified judgments and generation receipts](../../../benchmarks/results/listening075.json)

| Listener | Identity | Timing | Intensity proxy | Acting accepts | Mean seconds | Mean USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| gemini-4-neon | 5/8 | 2/4 | 4/4 | 2/8 | 7.17 | 0.010780 |
| gpt-6.3-astra | 6/8 | 4/4 | 4/4 | 1/8 | 2.92 | 0.005905 |

Acting accepts are counts, not quality scores. No abstentions. All 48 judgments verified by replay with unique IDs. Estimated USD 0.0264135 generation plus 0.400441 listening, total 0.4268545. Requests used the same pricing assumptions as attempts 072 and 074. No provider retries. Single pass with no claim of statistical superiority.

## Blind director calibration

Local revision 165 included 24 of 24 blind calls, 11 keeps and 13 rejects, with 13 usable, 10 unusable and one uncertain. No judge explanations were rated. Only aggregate findings and distinctions are retained here. The frozen key and provider scores above remain unchanged.

| Judge | Identity | Timing | Intensity | Acting | Total agreement | Kept takes rejected | Rejected takes accepted |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Astra | 8/8 | 2/4 | 3/4 | 5/8 | 18/24 | 3/11 | 3/13 |
| Neon | 3/8 | 4/4 | 3/4 | 4/8 | 14/24 | 8/11 | 2/13 |

Both judges rejected three of four kept acting choices. Astra rejected seven of eight acting examples. A rejection matching the director can still be for a different reason. Three of four acting rejections mentioned perceived voice drift. The judge explanations sometimes emphasized intensity instead. Do not infer a correct diagnosis or adopt a veto from binary agreement.

Five disagreements with the control key are **ambiguous for perceptual use**. Two genuine swaps sounded continuous to the director and Astra. Keep source identity separate from perceived continuity. Two clean 1.06× edits were insufficiently noticeable. Keep speed measurement separate from audible change. One reduction lost the requested emotion. The intensity proxy has no lower bound on anger. No incorrect source labels demonstrated. These limitations block automatic rejection and are non-runtime-blocking for manual auditions. Test separate continuity, direction magnitude, retained emotion and audible defect questions on fresh material before any adoption. Treat these reviewed cases as development examples.
