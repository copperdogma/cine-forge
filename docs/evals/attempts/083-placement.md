# 083 · Does moving the second cue change the voice?

1 January 2027 · Codex GPT-6 · 199 and 244. Follow-up to 082. George had two definite mismatches and two uncertainties. That trial changed wording and position together. Use the same two ordered tags and exact spoken text within each pair. Put both tags up front or move the second to a clause or sentence boundary. Each of four longer original lines gets both conditions on v4 and Turbo for George and Sarah. Two broad and two layered readings per preset. One neutral reference per preset. Thirty-two takes plus four references, up to 64 serial Astra and Neon calls, shared USD 5 ceiling. Fresh catalog checks for configured routes. No private material or cloned voices. No retries or default changes.

Measure within-take speaker change as the primary endpoint. Tabulate paired changes in both directions and abstentions for each listener, voice and engine. Compare against matching the reference and meeting direction. Collect plausible tones independently with subtle, moderate or strong intensity and optional primary label. Flat and unclear are exclusive. No requirement to identify one correct emotion. Multiple labels need not occur simultaneously. Record credible acting separately. Blind listeners get no brief. Guided listeners get neutral audio and the same briefs without cue locations. Neither listener shares the generator provider. Human confirmation required. One stochastic draw per cell, unequal scripts across boundary types and potential effects of front-loading both tags limit causal claims. Longer text alone is not isolated.

## Automated results

Both judges must agree. The 083 joint diagnostic requires acting, reference identity, within-take stability, integrity and direction. It no longer requires unique emotion recognition. Keep earlier strict scores separate.

| Group | Engine | Position | n | Acting | Voice | Stable | Integrity | Direction | Joint |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| broad | elevenlabs/eleven-v4 | front | 4 | 4 | 4 | 4 | 4 | 4 | 4 |
| broad | elevenlabs/eleven-v4 | middle | 4 | 4 | 3 | 3 | 3 | 3 | 3 |
| broad | elevenlabs/eleven-v4-turbo | front | 4 | 4 | 4 | 4 | 4 | 4 | 4 |
| broad | elevenlabs/eleven-v4-turbo | middle | 4 | 4 | 3 | 3 | 3 | 3 | 3 |
| nuanced | elevenlabs/eleven-v4 | front | 4 | 4 | 3 | 3 | 3 | 3 | 3 |
| nuanced | elevenlabs/eleven-v4 | middle | 4 | 4 | 4 | 4 | 4 | 4 | 4 |
| nuanced | elevenlabs/eleven-v4-turbo | front | 4 | 4 | 3 | 3 | 3 | 3 | 3 |
| nuanced | elevenlabs/eleven-v4-turbo | middle | 4 | 4 | 4 | 4 | 4 | 4 | 4 |

[Raw reviews](../../../benchmarks/results/emotion083.json) and [aggregate](../../../benchmarks/results/emotion083-scores.json). USD 0.439200 billed synthesis plus USD 1.288161 estimated listening, USD 1.727361 total. Each judge's paired counts below use front → middle. A missing transition has count zero.

- gpt-6.3-astra, elevenlabs/eleven-v4, sarah · stable→stable 4
- gpt-6.3-astra, elevenlabs/eleven-v4, george · stable→stable 4
- gpt-6.3-astra, elevenlabs/eleven-v4-turbo, sarah · stable→stable 4
- gpt-6.3-astra, elevenlabs/eleven-v4-turbo, george · stable→stable 4
- gemini-4-neon, elevenlabs/eleven-v4, sarah · stable→stable 2, stable→unsure 1, unsure→stable 1
- gemini-4-neon, elevenlabs/eleven-v4, george · stable→stable 4
- gemini-4-neon, elevenlabs/eleven-v4-turbo, sarah · stable→unsure 1, stable→stable 2, unsure→stable 1
- gemini-4-neon, elevenlabs/eleven-v4-turbo, george · stable→stable 4

## Interpretation before director ratings

Both listeners called all eight George pairs stable in both conditions. Astra also called all Sarah pairs stable. Neon abstained on four Sarah recordings, two per placement. These are **ambiguous**. In particular its brief explanations sound favorable while the structured answers express uncertainty across voice, drift, script and direction. Preserve those abstentions. Joint approvals total 14/16 in each condition. Neither listener identified a definite internal switch. This does not rule out drift. In 082 Astra missed both director-confirmed mismatches. No golden assignment error found. Automatic identity signoff remains runtime-blocking. Assisted listening is non-runtime-blocking. The next check is whether the director actually hears stable-to-drift transitions, especially for George. Separate pauses inside sentences from sentence breaks and inspect reversals too. Avoid interpreting the paired comparison as a length effect.

## Reproduction

Use `PYTHONPATH=src .venv/bin/python` with scripts under `benchmarks/scripts/`. Offline `score083.py` verifies the recorded A/B assignments, media, matrix and reviews. `emotion083.py` then `listen083.py` also replay original local receipts. A fresh run requires new frozen paths and an access and cost check before using the repo provider wrapper with `emotion083.py --live`, `emotion083.py --billing` and `listen083.py --live`. Preserve this cohort.

Use `room083.py build`, `room083.py serve --port 8809`, `room083.py check` and `room083.py score`. Voice match and internal change are separate questions. For drift only, accept means yes, a speaker change was heard. Compare the two conditions within preset, engine and line. Keep private notes, order and revisions local. Original and corrected scores remain separate after reveal.

## Director stopped review · 2027-01-02

Closed at guided revision 249 with 32 first impressions and 10 guided responses. Preserve the private snapshot. No further ratings expected. This supersedes the pending director check above. No human panel score, paired drift conclusion or adoption decision. Automated measurements remain historical observations only.

**Golden-wrong for isolating vocal sarcasm.** The words themselves suggested sarcasm. A warm or deadpan reading can communicate the intended joke perfectly. The blind task conflated perceived meaning with evidence from delivery. The director selected warmth on 31 of 32 takes, moderate on 28. Four scripts repeated eight times each covered only two closely related directions. **Ambiguous** whether the narrow range reflects the prompts, scripts or generators. Do not attribute it to model failure. George's stability remains unresolved.

Separate future listening tasks. Test identity with short matched comparisons across varied scenes, asking only about a perceived speaker change. For expressive range, vary direction on the same neutral words. For scene fit, retain context and allow the text to carry irony. Score audible emphasis only if explicitly requested. Pilot a few examples before expanding.
