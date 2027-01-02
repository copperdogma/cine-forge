# 086 · Who are they speaking to?

2 January 2027 · Stories 199 and 244 · Advisory capability detector

The [broken cup](085-misses.md#director-calibration--2027-01-02) suggested that a credible emotion can coexist with the wrong relationship. Isolate the intended listener before trusting approval of an entire scene. See [voice performance design](../voice-performance.md) before changing the prompt.

**Superseded for delivery isolation.** The director found the wording suggested an audience before hearing the acting. See [087](087-audience.md) for screened replacements. Preserve the incomplete 086 responses separately.

## Frozen design

Each of three adult presets speaks a different neutral line four times. Only the listener phrase changes within a quartet. Every reading asks for moderate sadness and composure. There is no reward for weeping. These are recognizable scene situations, combining relationship, age and circumstance. Success cannot identify which attribute did the work. Different lines and presets prevent comparisons across generators.

| Actor | Route | Voice |
|---|---|---|
| elevenlabs/eleven-v4 | OpenRouter | Daniel |
| elevenlabs/eleven-v4-turbo | OpenRouter | Sarah |
| gemini-3.8-flash-tts | Google | Kore |

Model discovery confirmed both maintained listeners. GPT-6.3 Astra via Responses and Gemini 4 Neon via generateContent each receive one WAV per request, medium reasoning, 4096 output tokens, identical structured instructions. No actor prompt, target, preset, director data or neighboring clips. Neon shares a provider with Flash. Audio recognition requires hearing the recording, so the two audio listeners supply the semantic judgments. Code verifies exact source and receipt alignment, duplicate detection, schema and counts. No text-only referee.

12 fresh syntheses, 24 independent listens. Shared USD 5 ledger before dispatch, serial, no semantic retries. Recheck missing billing receipts without regenerating. The blind room samples three per quartet according to the frozen omission list, shuffles locally and hides assignments until reveal. Repeated lines may provide comparison cues for humans. Allow the same choice repeatedly. Preserve uncertainty.

## Interpretation

Measure exact recovery separately for each judge and for both simultaneously over all 12, with abstention rates and disagreement counts. An abstention earns no recognition credit. Even shared misses are ambiguous until calibrated. The requested listener is production metadata. The director's blind perception is a separate reference. Compare only decisive director answers for listener calibration and report the rest separately. No automatic rejection, default change or claim of population performance.

## Replay

From the evidence checkout, use these offline commands.

```sh
export PYTHONPATH=src
.venv/bin/python benchmarks/scripts/score086.py
# Full replay also requires local output/evals/audio086 receipts
.venv/bin/python benchmarks/scripts/audience086.py
.venv/bin/python benchmarks/scripts/room086.py build
.venv/bin/python benchmarks/scripts/room086.py serve --port 8812
.venv/bin/python benchmarks/scripts/room086.py score
```

For a fresh baseline use an isolated output identity and the repository provider wrapper with `audience086.py --live`. The same identity resumes missing calls and checks existing ones. Never overwrite the original. Keep original audio hashes fixed for future listeners. New generators need fresh recordings and independent ratings. Keep the listener menu, dialogue and base direction constant for comparisons. Check for spoken instructions or changed words before attributing success to acting.

## Results

12 unique WAVs and 24/24 verified structured answers. Both recovered the intended listener on 0/12. The two choices differed on 1/12. USD 0.426279 including router billing and usage-based estimates, ledger exposure USD 0.427719. Mean listening latency and cost are in the registry.

| Listener | Exact | Other audience | Unsure |
|---|---:|---:|---:|
| Astra | 0 | 1 | 11 |
| Neon | 0 | 0 | 12 |

| Intended | Astra | Neon |
|---|---|---|
| employee | unsure | unsure |
| friend | unsure | unsure |
| child | unsure | unsure |
| child | unsure | unsure |
| parent | unsure | unsure |
| child | unsure | unsure |
| friend | unsure | unsure |
| parent | friend | unsure |
| employee | unsure | unsure |
| friend | unsure | unsure |
| employee | unsure | unsure |
| parent | unsure | unsure |

All misses and abstentions are **ambiguous** for cause. Automatic enforcement remains runtime-blocking. Assisted review is non-runtime-blocking. No label changes, model selection or rollout.

Astra interpreted the invitation as a peer exchange based on a relaxed register and rising ending. This disagrees with the parent assignment but could be a reasonable reading. Both judges often cited pauses and gentleness compatible with multiple listeners. With 23/24 abstentions we cannot separate prompt caution from weak acting cues. After director review, consider collecting a best guess alongside uncertainty on the same files in an independent run. Preserve this baseline.

[Evidence manifest](../../../benchmarks/results/audience086-manifest.json) · [Generator and judge receipts summary](../../../benchmarks/results/perform086.json) · [Assignments and answers](../../../benchmarks/results/listen086.json)
