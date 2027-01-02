# 076 · Does autonomous iteration improve the performance?

1 January 2027 · Stories 199 and 244 · spec 4, 7 and 10

## Frozen decision contract

The eventual test is a directed film evaluated by its director. Until the whole film exists, test one complete dialogue loop. In 075 both models would have rejected three of four generated performances the director liked. Two real actor swaps sounded continuous, a measurable speedup was imperceptible and one reduction erased anger. These motivate five separate quality checks. No ADR governs this temporary room. No default or adoption decisions. Both judges and both stock engines retain the exact endpoint configuration from 075. Current catalogs and prices checked. Use the same common serial reservation logic. Up to 104 requests, no retries or substitutions, stop on missing receipts, invalid responses or USD 5. No personal material to providers. Use custom native runners for waveform order, closed-loop instructions and local labels.

1. Measure six signal properties with positive and negative controls. Require all 12. Inspect all 24 generated signals independently.
2. Ask both judges whether the 8 actor pairs from 075 sound continuous. Compare with blind decisions at revision 165. Keep actual identity as a separate control.
3. Ask both to judge the 8 timing and intensity pairs on perceptible compliance including retained anger. Compare with blind decisions. Keep measured changes separate.
4. Ask both judges to predict whether the 8 generated retakes are convincing, independent of the requested edit. Compare with the director's original personal preference ratings of 4 or 5 versus 1 to 3. This is a preference proxy. Keep/Reject is distinct. Use the new blind acting comparison as an additional independent outcome.
5. Generate three performances for each of eight new lines. Use fixed stock voice within line. Astra hears each take separately and gives actionable direction for the next, always retaining the original brief. Neon hears all three in shuffled order without history. Among Astra-accepted takes prefer Neon's pick if eligible, otherwise highest Astra acting score then earliest. If none accepted, prefer uncertain over rejected then apply the same ranking. Preserve all first takes including unchanged selections. No paid inference after director ratings. Require more overall wins than losses and at least five wins across all eight to call promising. Report ties, neither and unchanged separately. Await the human comparison before claiming improvement.

For 2–4 record false accepts before false rejects, also abstentions, individual agreement and cost. Aim for no false accepts and at least 7/8 agreements per axis for a promising signal. One reviewer, small panels and known development data preclude adoption. New prompt results on 075 measure calibration only. Report direction, acting and overall independently in the new room. Models may favor their own provider's speech. Different scripts across generators preclude ranking engines. No independent proof of improvement from the selectors' own choices.

## Technical results

[Measurement key](../../../benchmarks/fixtures/technical076.json) · [Results](../../../benchmarks/results/technical076.json)

The signal check matched 12/12 frozen controls. The intended speedup measured 1.0559× from duration. A −3 dB level change and an interior pause of about 261 ms were measured independently. These controls are matched edits. Duration alone cannot distinguish articulation rate from changing pauses. Gap detection uses digital zeros. Neither generalizes to arbitrary natural pauses. No control errors. All 24 level-matched WAVs passed format and basic signal checks. This diagnostic cannot determine whether the requested words were spoken.

## Iteration run and evidence review

[Scripted briefs](../../../benchmarks/fixtures/iteration076.json) · [Full record with selections, contains spoilers](../../../benchmarks/results/iteration076.json)

Eight new lines, three performances per line and 56 paid requests. Estimated USD 0.3045825 including USD 0.018220 for the eight initial reads. Approximately 16.7× the generation-only initial cost, including critiques and selection. All initial reads passed Astra's gate. There were 19 accepted performances, four rejections and one uncertain read across the full panel. Neon picked an accepted take in every case. It retained the original three times and chose a revision five times. Those are actions, not human wins. With three unchanged selections, achieving five wins requires every changed pick to win. The goal remains fixed. No forced replacements.

Two revisions of one line included spoken commentary. One omitted the line entirely and another prefaced it with extra speech. **Model-wrong** on script fidelity for both generated revisions, verified by listening. Astra caught both, and neither was selected. This blocks unreviewed use of generated dialogue. It does not block the blind review. Two other revisions fell short on emotional emphasis according to the critic. These and the uncertain opening syllable are **ambiguous** pending human review. Delivery and voice preference are subjective. The critic and selector sometimes disagree on relative strength, and the selectors saw different contexts. This is a system comparison with a single first take, not a causal estimate of feedback versus repeated sampling.

One three-recording request totaled 16.95 seconds. The legacy 16-second preflight stopped before submission. The three-clip Neon limit now allows up to 24 seconds. At [32 tokens per second](https://aistudio.google.com/docs/audio#technical-details), that uses 768 audio tokens within the same 4096 input reservation. Single and paired requests are unchanged. Replayed existing receipts and submitted only the missing request. No truncated clips, retries, altered prompts or new selection criteria. Google stateless synthesis lacked interaction IDs on its 12 generations. Retained script, model, audio, request and usage checks as in 075. No production promotion.

A and B are balanced across the panel and the changed subset to within one case. The server hides the key until all three questions are answered for each pair and the director reveals the results. If the original won the selection, both clips are identical and the outcome is unchanged regardless of rating. These are also useful listening consistency checks. The first reveal saves the blind comparison separately from later edits.

## Perceptual continuity

[Paired verdicts](../../../benchmarks/results/perception076.json)

Astra matched 6/8 blind judgments and all 8 actual actor IDs. Neon matched 2/8 blind judgments and 4/8 actor IDs. Neither met the 7/8 human agreement threshold. Neither accepted either of the two pairs the director rejected. A reject-everything baseline would do exactly as well as Neon, so zero false accepts alone cannot qualify a judge.

- **Model-wrong** on take-01, 08, 11 and 17 for Neon. Same actor confirmed in each pair. The director heard continuity. The listener relied heavily on changes in resonance, articulation and brightness despite contrasting emotional deliveries.
- **Ambiguous** on take-06 and 20 for both. Both correctly identified different actors where the director perceived continuity. A single listener cannot establish the general audience threshold. Astra gave different verdicts on these pairs under the prior wording. No causal prompt attribution across single calls. No golden corrections. Block autonomous continuity decisions, retain both kinds of evidence for advisory review.

## Perceptible direction

[Paired verdicts](../../../benchmarks/results/compliance076.json)

Neon matched 8/8 director decisions (0 false accepts and 0 false rejects). Astra matched 6/8 (2 false accepts and 0 false rejects). No abstentions. Only one Keep means rejecting everything would score 7/8. That trivial policy meets the numerical target, so do not use this target alone to approve a model. A new set needs more convincing positive edits, with tempo changes bracketing the perceptual threshold and smaller emotion differences.

- **Model-wrong against director intent**, Astra on take-03 and take-07. It heard smooth acceleration and accepted it. The director could not hear enough change. The positive tempo control confirms the change can be measured. **Ambiguous perceptual threshold** across listeners, not a broken measurement. Neon's take-07 claim of unchanged timing is **model-wrong as an exact physical explanation** even though its verdict matched perception.
- Both judges identified the loss of anger on take-04 after the new instruction explicitly asked for anger to remain. This case informed the prompt. Both correctly rejected the two choppy edits and two more intense reads. No demonstrated golden errors. Automatic acceptance remains blocked. Keep separate signal and direction feedback.

## Acting preference

[Single-read judgments](../../../benchmarks/results/artistry076.json)

The eight performances are the generated subset of 075. The director gave five of them four or five stars. We used that boundary as a predeclared proxy for strong preference, separately from the four Keep decisions. Neither listener reached the threshold.

- Astra matched 6/8, with two false accepts on take-09 and 16. Both are **ambiguous for acting**. The director had heard a reference and flagged voice changes. Astra heard only the performance and praised its inflection. The task cannot isolate acting quality from prior context. On 16 Neon also heard a possible mispronunciation. Playback suggests a stumble, but no independent transcript verifies that specific claim.
- Neon matched 5/8 with no false accepts and three false rejects on take-05, 13 and 14. The listener objected to the opening exhale, phrasing and fear intensity respectively. **Ambiguous** preferences. On 13 the director gave a high star rating despite rejecting the take. A star threshold alone should not stand in for casting or direction. No demonstrated golden errors. Runtime-blocking for automatic taste decisions. For repeat studies use explicit acting comparisons as in the new room.

## Accounting and limitations

All 104 calls completed with estimated spend USD 0.6719325 including USD 0.367350 for fresh calibration. Checked the shared ledger and individual provider receipts. Twelve stateless generations have no ID. The remaining 92 IDs are distinct. Native pricing assumptions as in 075 using [Google pricing](https://aistudio.google.com/docs/pricing), [Astra](https://developers.openai.com/api/docs/models/gpt-6.3-astra) and [GPT-Audio](https://developers.openai.com/api/docs/models/gpt-audio-1.5). Single serial pass, no provider retries. Mean latency and estimated cost per request are in the registry. Keep human choices local. The next evidence for the fifth question is the eight blind comparisons in the [audition room](http://127.0.0.1:8802/). Do not infer human wins from selector confidence.

## Director outcome

[Blind aggregate, local revision 71](../../../benchmarks/results/iteration076-blind.json). Verified the session binding and compared the decoded WAV bytes served for every pair. Only pairs 1, 2 and 8 were identical. The director identified all three before reveal. These are original selections. They tie on acting and direction, but all three received Neither overall.

Among five changed pairs the system won three overall, lost one and received one Neither. Acting and direction each had two wins and three ties. The planned result is 3/8 wins, below 5/8. Four Neither votes across the whole panel expose a limitation in counting unchanged separately. Preserve both an unchanged count and a cross-cutting Neither count. They overlap.

- **Model-wrong against director intent** on pairs 1, 2, 3 and 8. All had an accepted candidate, yet the director would keep neither presented reading. The missing qualities were fading confidence, sleepy intimacy, tentative hope and quiet urgency. The three retained originals were all judged insufficient. This blocks automatic approval. The director did not hear every discarded take, so generation failure versus poor selection is unresolved.
- **Ambiguous preference** on pairs 4 and 7. Both tied on acting and direction, with opposite overall preferences. Pairs 5 and 6 favored the revision across all dimensions. No evidence of an incorrect pairing. No new provider calls.
- For the next test, present all three takes blind for rejected scenes and allow rejecting every take. Measure whether an acceptable option existed separately from whether the system chose it. Keep the original eight-case denominator.

## Three-take follow-up on four rejected scenes

Blind follow-up revision 18. Verified the saved room binding, all 12 embedded clips against the generated WAVs and each chosen performance against the prior room. No new model calls. The original 3/8 result stands. The follow-up deliberately selected only the four Neither cases.

- **Selection disagreement** on the window and confidence lines. The director preferred a previously unheard revision in each case. Astra had already accepted both with an acting score of 4/5. Neon preferred a different eligible performance. On the confidence line, Neon specifically penalized the hesitation the director's chosen take contained. This isolates two missed choices at ranking time. It does not establish which feature drove preference.
- **Ambiguous across presentations** on the whale and glass lines. The chosen take was the original system pick in both cases and had received Neither when presented twice in the first room. This is relative preference evidence. Do not infer that either cleared a stable release threshold. On replay of the actual whale panel, A gave commentary, B read just the line, C added commentary before the line. The note's letter reference conflicts with playback. Retain the saved B choice without imputing intent. Both faulty generations had been filtered from the original comparison.
- No Reject all three choices. No evidence of a complete three-take failure under this presentation. Test absolute acceptability independently of ranking. The restricted follow-up cannot estimate a general ranking error rate or replace the initial blind score. Autonomous signoff remains blocked.
