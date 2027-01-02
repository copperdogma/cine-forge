# 088 · How much does the answer format affect audience recognition?

2 January 2027 · GPT-6 Codex · Stories 199 and 244 · Advisory calibration

[087](087-audience.md) left 15 of 18 judgments unresolved on nine intact performances. Keep the three failed recordings excluded. Replay the same nine individual WAVs through Astra and Neon with one fresh request per prompt per recording. Freeze the [rules, schemas, order and hashes](../../../benchmarks/fixtures/listen088.json). Score against [blind director revision 17](../../../benchmarks/results/perform087-director.json). The director and the original performance brief agree on six of nine. Neither the assignment nor the director answer appears in any request.

- Original permits uncertainty. Verify against the original request hashes and require new provider response IDs.
- Forced requires one of four choices. Probability requests four integer percentages. Use the unique largest share as the prediction. Tied leaders get no credit. Invalid sums are failures without a semantic retry.
- Primary measure is exact agreement over nine, including unanswered cases in the denominator. Record competing choices, unresolved answers, and separate target recovery. For probabilities, average the share assigned to the director answer and sum squared errors across four classes per clip, then average across clips (multiclass Brier, lower is better). Uniform predictions give 25% and 0.75. Always choosing parent matches four of nine on this sample. That descriptive baseline uses knowledge of the sample.
- Same medium reasoning and 4096 output tokens as 087. One request at a time in each of three independent processes capped at USD 1.65 each. Each first pair tests transport. Native [Responses](https://platform.openai.com/docs/api-reference/responses) and [generateContent](https://ai.google.dev/api/generate-content) adapters verify model identity and usage. Catalog checks confirmed both models. Neon shares a provider with four Flash recordings. No new speech generation, human data upload or runtime changes.
- This is development data. Prompt variants were motivated by these director ratings. One pass cannot separate stochastic variation from generalization. Assess any preferred approach on fresh dialogue and blind ratings before adoption. A difference from the director is a miss on agreement, with the cause ambiguous. Intended delivery alone cannot override what a person heard.

## Reproduce

From the evidence checkout run the following for offline receipt verification and scoring. The scorer also runs independently of the local provider receipt directory. Original live execution used the CineForge provider wrapper with `--live` on each listener process. Use new output paths for a fresh run.

```sh
export PYTHONPATH=src
for arm in original forced probability; do
  .venv/bin/python benchmarks/scripts/listen088.py "$arm"
done
.venv/bin/python benchmarks/scripts/score088.py
```

[Scores and case-level evidence](../../../benchmarks/results/score088.json) · [Manifest](../../../benchmarks/results/listen088-manifest.json)

## Results

USD 0.785998 estimated exposure across all calls. All counts out of nine. Time and cost are per recording.

| Model | Prompt | Director match | Other choice | Unsure | Tie | Invalid | Brief match | Seconds | USD |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-6.3-astra | original | 2 | 1 | 6 | 0 | 0 | 3 | 4.54 | 0.00633 |
| gemini-4-neon | original | 1 | 1 | 7 | 0 | 0 | 2 | 13.47 | 0.02457 |
| gpt-6.3-astra | forced | 5 | 4 | 0 | 0 | 0 | 4 | 4.64 | 0.00671 |
| gemini-4-neon | forced | 5 | 4 | 0 | 0 | 0 | 4 | 10.73 | 0.01891 |
| gpt-6.3-astra | probability | 4 | 5 | 0 | 0 | 0 | 4 | 6.43 | 0.00841 |
| gemini-4-neon | probability | 5 | 4 | 0 | 0 | 0 | 4 | 11.98 | 0.02241 |

Astra assigned the director label 35.3% on average (Brier 0.6282), Neon 33.9% (0.6668). Both beat the uniform reference. All 18 distributions were valid with unique leaders. Forced outputs agreed on every recording and skewed parent seven times. Both heard parent on both director friend answers and one director child answer. Both heard friend on the director employee answer, matching the production brief there. On the rain line directed to a child, Neon cited breathiness and a sigh as bedside cues despite the director hearing the intended child. The common sadness instruction may have favored a bedside reading. That hypothesis requires a controlled comparison.

Treat all perceptual disagreements as **ambiguous** for acting quality, incorrect for strict director agreement. Uncertainty from the original prompt is an abstention. Neon switched from nine abstentions in 087 to seven on identical requests, so changes can occur without prompt edits. All 54 IDs were fresh and offline replay passed. Automated approval remains runtime-blocking, assisted comparison non-runtime-blocking. Retain forced choice for an explicit best guess and distribution for uncertainty research. Do not deploy either as a gate. Next, balance listener counts and vary emotional context independently of addressee on fresh clips.
