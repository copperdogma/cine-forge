# 074 · Does direction-aware listening transfer?

2027-01-01 · Codex · Stories 199, 244 · audio-understanding and audio-outliers

## Decision before inference

Attempt 072 favored Neon on explicit defects. Attempt 073 tied on obvious edits, and both listeners missed the director's three subtle acting preferences. No production listener default. Test whether a single revised prompt distinguishes intensity from presence, voice continuity from pitch, and edit quality from numerical precision. Suppress unsupported demographic claims. Do not send labels, names, notes, or numerical measurements. Keep brief, files, order, schema, model and reasoning fixed for each paired contrast. Use the original pilot prompt as control. No post-result changes.

- Development panel. Fresh paired baseline and revision on all six generated comparisons for both gemini-4-neon medium4096 and gpt-6.3-astra medium4096. Use the existing, narrow judge brief, including pitch only where specified. Report binary agreement with final choices as a preference diagnostic only, plus separate usability agreement on decisive cases. Do not infer why a usable take was rejected. Require at least two additional aligned acting calls out of three per model for a promising direction. No claim of generalization here.
- Regression panel. Neon revised prompt across all 16 original human/control cases and 12 paired faults. Compare against retained pilot/original scores. Safety requires zero new false accepts, no increase in false rejections or abstentions and at least five emotion matches. Preserve exact keys, flag naturalness disagreements separately. Not a fresh paired comparison on these 28 cases.
- Transfer panel. Freeze six new same-actor contrasts independently from model outputs, using CREMA-D voice-only listener strength differences on speakers outside the pilot. Fresh paired prompts on both models. Improvement requires at least one more correct than the paired original with no extra false accepts or abstentions. Relative intensity is a proxy for hearing degree, not the director's subjective taste. Do not use this panel to adjust prompts. If unavailable, report the gap.
- No authoritative promotion. Inspect evidence as well as decisions. Classify unsupported claims separately. One call per arm per case, alternate ordering, direct standard endpoints from 072 with unchanged identity and receipt validation, no retries or implicit fallback. Stop on invalid transport or budget. At most 76 calls, USD 5 including failed reservations. Only licensed public and existing synthetic fixtures. No new voice synthesis. Report mean latency, usage estimates and mismatches. Current Google and OpenAI catalogs and prices checked. Raw receipts stay in output/evals/audio074. No new ADR applies.

Before the transfer pass, check whether a simple loudness comparison alone predicts these intentionally pronounced contrasts. Use whole-utterance integrated LUFS by FFmpeg ebur128, lower second reading means accept. This diagnostic indicates a possible shortcut. It is not part of the adoption rule or a replacement for human intensity ratings. The [rated clips](../../../benchmarks/fixtures/delivery074-sources.json) represent five angry pairs and one happy pair. Speech content is unchanged from the pilot. This tests new actors, not new text. All six clips in the less intense role have mean voice-only intensity at least 17 points below their counterpart. Keep this check separate from production acting and human preference.

## What changed on the six generated performances

[Paired responses](../../../benchmarks/results/listening074-performance.json) · [Instructions, briefs and recording hashes](../../../benchmarks/fixtures/listening074-performance.json)

| Judge and prompt | Acting vs final | Pitch vs final | All vs final | Decisive usability |
| --- | ---: | ---: | ---: | ---: |
| Neon original | 0/3 | 2/3 | 2/6 | 3/4 |
| Neon revised | 1/3 | 2/3 | 3/6 | 3/4 |
| Astra original | 0/3 | 3/3 | 3/6 | 2/4 |
| Astra revised | 2/3 | 2/3 | 4/6 | 4/4 |

Each original arm reproduced all six earlier decisions. Only Astra cleared the development threshold. Four decisive usability labels were all positive, so the last column says nothing about catching unusable audio. Two uncertain ratings contributed only to the final-choice comparison. Local revision 579 supplies these judgments. They are absent from the requests. All six examples informed prompt design.

- **Ambiguous artistic preference**. Both original prompts identified an audible breath or sigh in the Flash performance and accepted it. Both revisions rejected the same cue as excessive. The revision explicitly mentioned theatrical sighs and exaggerated emphasis. This is evidence that instructions can change the decision criterion. It gives weak evidence of improved perception.
- **Ambiguous identity and restraint**. Astra reversed its rejection of the preferred GPT-Audio performance and explained the stress and conversational level. Neon still claimed the actor changed, despite fixed stock voice selection and the director hearing the same voice. A generator can drift. An assertion of a different actor is unsubstantiated. The original demographic descriptions disappeared, which demonstrates compliance with an instruction. Both models continued to accept the rejected Lite performance. The judges even describe the timing of “course” differently. No consensus acting label exists.
- **Model-wrong numeric explanations, ambiguous preference**. Both original judges put the Flash lift near two semitones despite a +7.21 median estimate. Astra originally described the GPT-Audio retake as lower despite a +0.84 median estimate. Its matching rejection therefore provides weak evidence. Both revised prompts accepted all three pitch retakes, including the usable one the director rejected. Lite measured +2.06. These are different readings, so the median differences do not prove constant transposition or establish what the director wanted. Retain measurement checks on known edits and separate subjective acceptability.

## Regression checks

[Neon responses](../../../benchmarks/results/listening074-regression.json) · [Frozen controls](../../../benchmarks/fixtures/listening074-regression.json)

The revised prompt matched all 12 outlier decisions and 9/10 other edit decisions. Eleven known failures caught, one of eleven good edits rejected, no abstentions. Same edit errors as the prior runs. Emotion fell from 6/6 to 5/6. The prespecified safety threshold held. Single historical comparisons cannot isolate the effect of wording.

- **Model-wrong** on pair-3, the known +6 dB gain. The endpoint may normalize volume. Keep a signal check. On voice-5 Neon reported neutral despite unanimous disgust votes and agreement from the director. Keep original emotion instructions for now.
- **Ambiguous** on retake-05. The edit met the pitch target, but the director heard unnatural timing and the revised judge still called it natural. Preserve both observations. On retake-01 the revised explanation uses timbre and resonance. A “deeper” sound does not establish a large pitch difference. On pair-6 the exact words were correct. That narrow result cannot override a director rejection for the whole take. No demonstrated golden errors.

## Unfamiliar actors and the decision

[Paired results](../../../benchmarks/results/listening074-transfer.json) · [Human ratings](../../../benchmarks/fixtures/delivery074-sources.json)

Both models got 6/6 with each prompt. No false accepts, false rejections or abstentions. Both described a change from conversational delivery to shouting or the reverse. The loudness-only baseline also got 6/6. Absolute differences ranged from 6.7 to 19.7 LU. No evidence establishes that either model relied on volume alone. The benchmark cannot distinguish that shortcut from acting judgment. Neither reached the required improvement on unfamiliar actors because both original scores were already at ceiling.

Retain Neon as the advisory fault-screening baseline and Astra with revised instructions as the next acting candidate. No default changes. These gaps are **runtime-blocking** for autonomous acceptance or rejection and **non-runtime-blocking** for assisted audition. Compare both on new scenes with independently rated degrees of restraint, matched levels and misleading loudness cues. Require blind human review of the finished clips, repeat a subset to measure instability and reserve a separate set for future model changes. This run does not establish an irreducible model limitation.

## Run accounting

All 76 unique responses replayed offline with matching requests, usage and decisions. No retries. Estimated USD 0.535308 of 5.00 using the [Google](https://aistudio.google.com/docs/pricing) and [OpenAI](https://developers.openai.com/api/docs/models/gpt-6.3-astra) rate assumptions in the runner. Timings are per request from a single serial run.

| Panel | Model | Original seconds / total USD | Revised seconds / total USD |
| --- | --- | ---: | ---: |
| Six generated | Neon | 10.94 / 0.048930 | 10.19 / 0.059058 |
| Six generated | Astra | 3.56 / 0.033752 | 3.82 / 0.039360 |
| 28 regressions | Neon | historical | 5.88 / 0.223203 |
| Six unfamiliar | Neon | 4.98 / 0.035142 | 6.99 / 0.037815 |
| Six unfamiliar | Astra | 2.54 / 0.027640 | 2.40 / 0.030408 |
