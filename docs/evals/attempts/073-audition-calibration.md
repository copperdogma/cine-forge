# Attempt 073 · Outlier detection and director calibration

1 January 2027 · Codex · audio-understanding · Stories 199 and 244

## Decision before testing

The ideal is an exact performance given adequate direction. Detect unusable audio before asking the director to audition it. Preserve legitimate variation and keep aesthetic choices with the director. Attempt 072 found Neon matched 6/6 emotions and 9/10 edits, but accepted a large pitch overshoot in a generated line. A different opinion about restrained irritation remains ambiguous. ADR-003 keeps direction upstream. No ADR defines listener qualification.

Hypothesis — changing the instruction from exact conformance to serious faults will reduce excessive rejection without allowing obvious defects through. Compare the frozen 072 instruction to one outlier-focused instruction on the same gemini-4-neon medium 4096 adapter. Two arms per pair, no new synthesis. Use 12 held-out transformations of public synthetic dialogue, six obvious failures and six acceptable variants. Freeze ordered hashes, labels and briefs before any requests. Same base speech as the development pool, so this is a diagnostic test of unseen transformations only. Counterbalance arm order. One serial pass, at most 24 calls with USD 5 combined limit including any probes. Stop on invalid transport. Preserve all receipts. No tuning against the results.

Report false accepts among six faults and false rejects among six usable takes separately, plus abstentions, escalation load, mean latency and cost. An improvement requires at least one fewer mistake with zero additional false accepts or abstentions. Require zero missed faults and at most one rejected usable take for further trials. Ties inconclusive. No production activation from one small panel. Report the combined policy separately. Code measures technical evidence and limits actions. A bounded decision model remains unqualified on these tasks. The full audio model supplies audible reasons for a director to critique. Uncertainty goes to review. No preference label automatically becomes ground truth.

Blind the user to the generator, the judge names, verdicts and expected outcomes at first. Keep take usability, personal preference, and agreement with each judge's decision and reasoning separate. Save the initial answer and amendments. The permanent baseline is the replayable test and ratings, while specific interventions can retire when sustained held-out director evidence supports removal. Preserve the 072 panel without rescoring it under new criteria.

Director approved the paired blind view followed by anonymous critique and 24 requests within USD 5. Use the exact 072 Neon adapter, standard USD 3/15 per million input/output, no changes to reasoning, output or sampling. Both prompts on each fixture count as one distinct listener for triage. Identity, cost and raw evidence checks precede scoring. New 073 key fixes both prompts and the two source hashes. No production material.

## Result · Inconclusive difference

The two prompts tied. Neither qualifies as an improvement. Retain the original comparator. All 24 native responses were complete and replayed against the [frozen key](../../../benchmarks/fixtures/retakes/panel.json) and [results](../../../benchmarks/results/audio-outliers-20270101.json). The six paired briefs covered truncation, missing words, pitch overshoot, a dropout, an actor substitution and repetition. The positive controls varied timing, level or pitch. Measured total provider spend was approximately $0.184221 from returned usage. No retries.

| Prompt | Missed faults | Rejected usable | Abstained | Mean seconds | USD |
|---|---:|---:|---:|---:|---:|
| Original | 0/6 | 0/6 | 0 | 6.23 | 0.093741 |
| Outlier | 0/6 | 0/6 | 0 | 4.91 | 0.090480 |

Review of all explanations found one shared failure on retake-01. Both correctly reported a speaker switch but claimed a much lower male voice. **Model-wrong** on the claimed large pitch difference. The neutral originals differ by less than 1 Hz in median voiced pitch. The gender inference is unsupported and irrelevant. No decision disagreements or identified golden errors. These deliberately stark edits do not establish acting judgment. Timing differences in a single serial pass do not establish a speed winner.

## Three-layer behavior

1. The signal check catches unusable audio. Measures include duration, RMS level and median voiced pitch. Compare with the requested change where applicable. A disagreement requests review. Metered quantities cannot establish emotional truth.
2. The listener supplies a decision and an audible reason. The same model run under different prompts counts as one source. All twelve controls therefore went to review in the conservative combined policy, including the six usable ones. No automatic fault rejection or pass on that panel. This high review burden is a limitation. Replaying the six real generated retakes with two distinct listeners yielded three unflagged and three needing review. The +7.21-semitone overshoot was held despite two accepts. No model has production authority.
3. The director records blind usability, optional preference, and notes. Emotion examples also request a perceived emotion. After reveal the initial rating is locked. A separate decision and explanation rating per anonymous listener precedes the source, prompt and final call. A final retake is an annotation only. No automatic paid requests or edits to the film.

These operational checks are temporary. The repeatable evaluation preserves the evidence needed to retire them. Revisit the review burden when testing fresh speakers and sentences, subtle near-boundary mistakes and multi-speaker overlaps. Keep director-labeled material held out from prompt development. Track misses, rejections and reviews at realistic prevalence separately from this balanced challenge set. A panel with six deliberate faults cannot establish the frequency of rare failures. No personal ratings contributed to this result.

## Director calibration after the run

The local reviewer made all 34 final calls and rated 99 of 100 listener explanations and verdicts. Treat the missing critique as unscored. Retain the frozen objective key and both prompt scores. The following observations change how to interpret them.

- **Ambiguous overall usability on retake-05**. The edit passed the pitch check, but the reviewer heard mechanical timing. Track edit artifacts separately. The generated Flash pitch retake was kept despite a large median shift. The prior magnitude disagreement is real, but insufficient to establish a failed performance. Treat a shift in median across independent readings as a review cue. Test precise intervals on controlled signal edits.
- **Ambiguous acting judgments**. In the restrained irritation comparison the reviewer kept the performance both models rejected, and rejected both performances they accepted. Include an independent measure of overacting and preserve the distinction between a pitch change and an actor change. Avoid unsupported claims about gender.
- **Acceptance and preference**. Usability is a minimum standard. A director may still reject a usable take. A model matching the words on a words-only check can miss a continuity issue. Report the scoped judgment separately from the director's final call. Do not treat the latter as a vote that every subcheck failed.

These labels are development evidence. Test the next prompt on unseen lines before making a capability claim. Personal notes and exports remain local.
