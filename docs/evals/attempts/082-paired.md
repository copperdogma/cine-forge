# 082 · Acting cues and competing interpretations

1 January 2027, GPT-6 Codex, 199 and 244. Compare audio-broad-delivery and audio-nuanced-delivery after 081. Discovery verified GPT-6.3 Astra and Gemini 4 Neon, the Google catalog confirmed Flash TTS, and OpenRouter listed both Eleven v4 routes. Same transports and rates as 081. Native tags versus natural language are different controls. Neon shares a provider with Flash. No real voices or ratings submitted.

Freeze three fresh lines. Rotate line assignment across model pairs and voices. Each model has two presets. Within a voice use identical text and intended scene across both prompt arms. Compare brief Eleven tags or Gemini scene plus direction with explicit playable beats. Record one neutral reference per preset. One draw per cell limits causal attribution. Use separate blind and guided requests. Retain 081 rubrics adapted for different lines, then test contrasting the strongest alternative in guided judgments on identical recordings. Shared blind votes avoid extra sampling noise. Both judges must accept every axis plus match the target blind for strict success. Treat this as diagnostic. Primary outcomes after human review are direction approvals and false acceptances on decisive director ratings. Report uncertainty and lost good takes separately. No adoption on proxy scores. Serial USD 5 cap, 42 renders and 72 listening calls, no automatic retries. Stop on missing evidence or budget exhaustion.

## Automated results

Both judges must agree. Arrows show baseline to revised judging on identical recordings. Tone and acting use a shared blind pass. Each row covers two voices and either two broad scenes or one subtext scene. These counts cannot be compared directly to the larger 081 set.

| Group | Engine | Acting cues | n | Tone | Acting | Voice | Integrity | Direction | Strict |
|---|---|---|---:|---:|---:|---|---|---|---|
| broad | elevenlabs/eleven-v4 | short | 4 | 0 | 4 | 2 → 4 | 2 → 4 | 1 → 1 | 0 → 0 |
| broad | elevenlabs/eleven-v4 | rich | 4 | 1 | 4 | 2 → 3 | 2 → 3 | 2 → 3 | 0 → 0 |
| broad | elevenlabs/eleven-v4-turbo | short | 4 | 1 | 4 | 0 → 4 | 1 → 4 | 1 → 2 | 0 → 1 |
| broad | elevenlabs/eleven-v4-turbo | rich | 4 | 0 | 4 | 2 → 2 | 2 → 1 | 3 → 1 | 0 → 0 |
| broad | gemini-3.8-flash-tts | short | 4 | 1 | 4 | 3 → 3 | 3 → 3 | 2 → 2 | 1 → 1 |
| broad | gemini-3.8-flash-tts | rich | 4 | 2 | 4 | 3 → 3 | 2 → 3 | 3 → 2 | 1 → 1 |
| nuanced | elevenlabs/eleven-v4 | short | 2 | 0 | 2 | 1 → 2 | 1 → 2 | 1 → 0 | 0 → 0 |
| nuanced | elevenlabs/eleven-v4 | rich | 2 | 0 | 2 | 1 → 2 | 1 → 2 | 1 → 0 | 0 → 0 |
| nuanced | elevenlabs/eleven-v4-turbo | short | 2 | 1 | 2 | 1 → 0 | 1 → 1 | 1 → 1 | 1 → 0 |
| nuanced | elevenlabs/eleven-v4-turbo | rich | 2 | 0 | 2 | 0 → 2 | 1 → 2 | 0 → 0 | 0 → 0 |
| nuanced | gemini-3.8-flash-tts | short | 2 | 0 | 2 | 2 → 2 | 2 → 2 | 1 → 1 | 0 → 0 |
| nuanced | gemini-3.8-flash-tts | rich | 2 | 0 | 2 | 1 → 1 | 1 → 1 | 1 → 1 | 0 → 0 |

[Raw reviews](../../../benchmarks/results/emotion082.json) and [aggregate](../../../benchmarks/results/emotion082-scores.json). Estimated USD 0.166498 synthesis plus 1.606419 listening, USD 1.772917 total. Eleven billing receipts plus token-based estimates. No repeated synthesis for the second judgment.

## Interpretation pending blind ratings

Astra moved six direction approvals to rejections and none the other way. Neon moved nine unsure votes to approval, three unsure to rejection, three approvals to unsure and one approval to rejection. The new prompt changes behavior in different ways. It cannot establish better calibration by itself.

- **Ambiguous** on competing readings and missed targets until director calibration. For example, Astra revised the first Sarah terror take after finding the second phrase flowed too smoothly despite the intake of breath. On Kore's revised sarcasm, an exaggerated rise could also be an enthusiastic greeting. Both judges flagged repeated words in Turbo George's revised terror recording. Treat this as suspected generator error against exact dialogue, subject to listening confirmation. Differences on voice and script despite fixed audio also indicate judgment instability. Single samples confound sampling noise with cue changes.
- No golden assignment error found in the paired scripts, receipt replay or clip hashes. Exact emotion recognition remains a diagnostic. Unresolved false acceptance risk is runtime-blocking for autonomous approval, non-runtime-blocking for assisted auditions. Keep defaults unchanged.

## Reproduction

Use `PYTHONPATH=src .venv/bin/python` and scripts under `benchmarks/scripts/`. Run `emotion082.py`, `listen082.py`, then `score082.py` for full offline replay with local receipts. The scorer also runs from retained evidence alone. Live execution requires separate frozen paths, current access and rate checks, and a bounded authorization. Use the provider environment wrapper with `emotion082.py --live`, `emotion082.py --billing` and `listen082.py --live` in sequence. Never replace this cohort.

Run `room081.py build` and `room081.py serve --port 8808` each with `--home output/evals/director-audition082 --report benchmarks/results/emotion082.json`. Only the reveal includes acting prompt assignment and original versus revised judge evidence. Run `director082.py` after completion to compare the two acting prompts by matched voice and direction, and each judge against the same human ratings. Use `--revision N` for subsequent corrections. Keep private notes and assignments local.

## Director calibration · 2027-01-01

Verified guided revision 320, all 36 first impressions and 36 guided ratings before reveal. [Aggregate](../../../benchmarks/results/emotion082-director.json) includes matched changes and anonymous counts. Each pair of judge rows shares the same human observations. Do not sum them twice. No new inference.

| Cue | Full direction yes / unsure / no | Keep / try / reject | Same voice yes / unsure / no |
|---|---|---|---|
| Original | 9 / 3 / 6 | 6 / 4 / 8 | 17 / 1 / 0 |
| Detailed | 14 / 3 / 1 | 11 / 1 / 6 | 15 / 1 / 2 |

Five matched direction rejections became approvals and one approval became a rejection. Terror accounts for four of the five net additional approvals (1 to 5 of 6), sarcasm rose from 4 to 5 and polite irritation held at 4. Keep counts went from 1 to 4 for v4, 3 to 3 for Turbo and 2 to 4 for Flash, each out of six. All 36 convincing. Both voice failures involved the detailed George sarcasm reads across the two Eleven engines. Both uncertainties involved Turbo George under polite irritation, with notes flagging a perceived change mid-line. Prioritize testing the same directions with a single continuous cue versus a mid-line cue. One sample per cell cannot establish the cause.

- **Ambiguous** on blind labels. The director found two to four labels plausible on many clips in both rounds. Of 23 guided successes, 14 had a different blind choice. Two of 11 exact matches missed direction. One conveyed fear but appeared afraid of the wrong person. Preserve recorded answers. Next use optional multiple plausible readings and a separate strength or clarity question. Keep distinct alternatives separate from simultaneous emotions. Never infer unrecorded choices or retroactively mark near matches correct.
- **Model-wrong relative to director** on definite direction disagreements. Astra approved 4 then 2 of 7 misses and explicitly rejected 3 then 6 of 23 successes. Neon approved 3 then 5 misses and rejected 0 then 3 successes. Joint approval still passed two misses and retained 12 then 10 successes. Astra approved every voice including both definite failures under both prompts. Neon withheld both originally and one after revision. Six uncertain direction votes and two uncertain voices remain ambiguous. No golden mapping errors found.
- Keep detailed cues as a candidate for broad emotion, with independent speaker review. Revised Astra merits further false-acceptance testing. Do not promote either judge prompt globally. Runtime-blocking for autonomous signoff, non-runtime-blocking for assisted auditions.
