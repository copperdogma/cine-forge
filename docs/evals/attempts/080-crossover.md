# 080 · Can a voice play both characters?

2027-01-01 · GPT-6 Codex · audio-character-crossover · Stories 199 and 244

The full film remains the ultimate test. In 079 the judges agreed on personality in 12/30 cases, with one voice per disposition. The new panel crosses Eleven v4, v4 Turbo, Gemini 3.8 Flash TTS and Lite with both stock voices and both profiles. Every voice performs both sides. Direction stays upstream per ADR-003. No specific calibration room ADR applies. Existing Gemini Flash runtime remains unchanged.

Four isolated renders per performance. Same longer everyday scene, quiet danger, reunion, then a different everyday scene a week later without carrying audio or chat history. The last tests independent recall from voice and role direction. Reuse the 079 blind review schema and both listeners. Require unanimous voice, sustained personality and correct blind profile on all four performances per engine. Acting and integrity remain separate mandatory checks. For each voice ask both listeners whether the opening and return still sound like one speaker across profiles. Count a crossover only if both profiles pass and the speaker matches. Same-provider bias possible. Uncertainty and disagreements withhold approval. Neither listener establishes human taste. No prompt selection, automatic retries or provider fallback. One USD 5 ledger, maximum 64 renders, 32 blind critiques and 16 cross-profile comparisons. Only stock actors and original synthetic text. No private feedback submitted.

Human panel mixes all 16 new reels with six prior listener disagreements and two consensus references. Separate the enriched calibration slice from fresh scores. Compare each judge to the director independently, preserving uncertainty, false accepts, false rejects and action preferences. Previously heard clips may be recognized. No production or licensing conclusions.

## How to reproduce

[Generation brief](../../../benchmarks/fixtures/crossover080.json) · [Listener instructions](../../../benchmarks/fixtures/listen080.json) · [Full results with spoilers](../../../benchmarks/results/continuity080.json). Compare voices within each family. ElevenLabs gets inline performance cues through the configured OpenRouter speech endpoint, Google gets a stock preset and natural-language direction. The instructions express the same intentions within different provider controls. Google stateless calls have usage but may lack provider request IDs. Retain the original local receipts and billing records. This trial cannot isolate effects of stock voice or prompting format across providers.

Replay in the same checkout with original receipts. Do not rerun paid generation against a frozen panel. Use fresh paths for subsequent experiments.

```sh
export PYTHONPATH=src
.venv/bin/python benchmarks/scripts/crossover080.py
.venv/bin/python benchmarks/scripts/listen080.py
.venv/bin/python benchmarks/scripts/room080.py build
.venv/bin/python benchmarks/scripts/room080.py serve
# Separate shell after ratings
PYTHONPATH=src .venv/bin/python benchmarks/scripts/room080.py score
```

The matching test only compares the first and fourth scenes across the two roles. The full four-scene critique separately tests continuity through fear and relief. The director hears the personality options and the situation without being told the intended personality. An Unclear or Unsure human response has its own count and supplies no definitive label. A listener abstention against a decisive label counts against agreement. A split decision remains ambiguous. Ratings and notes remain local. First reveal preserves a snapshot before subsequent corrections.

## Automated results

Each role column counts performances that cleared both listeners. Same actor compares the opening and later return across profiles. Crossover requires the same actor and two successful in-character performances per voice. Ready adds acting and dialogue integrity. Time is mean seconds per synthesis. Costs are totals in USD.

| Generator | Voice | Personality | Fit | Joint | Same actor | Crossover | Ready | Seconds | Render | Listen |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| elevenlabs/eleven-v4 | 4/4 | 4/4 | 4/4 | 4/4 | 1/2 | 1/2 | 1/2 | 2.08 | 0.14944 | 0.22503 |
| gemini-3.8-flash-tts | 3/4 | 2/4 | 2/4 | 0/4 | 0/2 | 0/2 | 0/2 | 3.24 | 0.04029 | 0.24895 |
| elevenlabs/eleven-v4-turbo | 4/4 | 4/4 | 4/4 | 4/4 | 1/2 | 1/2 | 1/2 | 1.33 | 0.07472 | 0.23873 |
| gemini-3.8-flash-lite-tts | 2/4 | 1/4 | 2/4 | 1/4 | 0/2 | 0/2 | 0/2 | 2.50 | 0.02743 | 0.23696 |

Estimated USD 1.241552 across 64 renders and 48 listener requests. Previously scored clips incur no extra cost.

### Interpretation before human review

In both Eleven configurations all four individual performances cleared the continuity criteria. Both listeners recognized George across the roles. On Sarah, Astra heard the same actor and Neon heard a change. The same split occurred for both Gemini presets in both versions. None cleared both voices. Across all eight comparisons Astra accepted every pair and Neon accepted two. These six mismatches are **ambiguous**. The supplied voice ID matches within every pair. This establishes preset identity while perceived identity remains open. Human reel ratings address continuity through four moments and blind personality recognition. They do not directly adjudicate whether two separate reels sound like the same actor.

Both judges passed 13/16 fresh reels on voice. Both flagged the reversed reserved Flash reading as losing speaker continuity, citing accent changes. This is a provisional **model-wrong** against the brief, pending human perception. The other two uncertain or split speaker decisions, five personality disagreements, acting and audio integrity splits are **ambiguous**. No evidence of wrong script or voice mapping. A mismatch on the direction or a missing required vote blocks autonomous clearance. These are non-runtime-blocking for director review. Keep the default unchanged. Retain the 079 disagreement slice separately and avoid treating these selected cases as representative. See the subsequent blind review below.

## Director calibration · 2027-01-01

[Aggregate scores](../../../benchmarks/results/room080-blind.json) from the first reveal at revision 247. All 24 ratings complete. No corrections at scoring time. Replay with the local key and original room snapshots using the score command above. Join case IDs using the private randomized order. The published aggregate excludes notes and order. No new provider calls.

| Fresh generator | Keep | Try | Reject | Same voice throughout | Intended profile identified |
| --- | ---: | ---: | ---: | ---: | ---: |
| Eleven v4 | 4 | 0 | 0 | 4 | 2 |
| Eleven v4 Turbo | 4 | 0 | 0 | 4 | 3 |
| Gemini 3.8 Flash | 2 | 1 | 1 | 3 | 4 |
| Gemini 3.8 Flash Lite | 2 | 1 | 1 | 3 | 3 |

The director heard a distinct, persistent personality in all 16. All eight open readings were recognized. Of eight reserved readings, four sounded reserved, three sounded open and one was unclear. The interface cannot separate a missing cue from an unlisted personality. Keep the original rating. Add a distinct alternative for a different personality before the next human trial.

The unanimous per-reel readiness check passed eight Keeps and held four Keeps, two Tries and both Rejects. The continuity portion alone passed nine Keeps. This is evidence for a conservative assisted screen. All eight ready readings came from the same model family. Three of those eight were kept despite a different or unclear profile. The director did not compare actors across separate roles. No autonomous casting clearance.

| Agreement on decisive fresh ratings | Astra | Neon |
| --- | ---: | ---: |
| Voice | 14/15 | 13/15 |
| Personality sustained | 13/16 | 13/16 |
| Heard profile | 9/15 | 12/15 |
| Acting | 14/14 | 13/14 |
| Words and audio | 15/16 | 15/16 |

- **Model-wrong against the director.** Flash Lite Kore in the open role lost vocal continuity. Astra accepted the voice and Neon abstained. Both judges heard reserved where the director heard open on v4 Sarah and Turbo George. Neither acting nor personality had a definitive human negative on the fresh panel, so high agreement cannot establish detection of failures in those dimensions.
- **Ambiguous.** The director rejected Flash Puck in the reserved role while marking the speaker question unsure. Both judges flagged drift. Both fresh rejections had positive acting ratings. Treat a human abstention as unlabeled. Retain the prior disagreement about the six cross-role comparisons. No evidence of a golden mapping problem.
- **Selected calibration.** Two Keeps and six Rejects on the eight older reels. On six earlier personality splits, one human response was unsure. Neon matched four of five decisive responses and abstained once. Astra matched one and rejected four personalities the director heard. Including the two consensus references gives 6/7 for Neon and 3/7 for Astra. Each judge accepted two performances the director found unconvincing on the six decisive acting ratings. The enriched sample cannot establish overall superiority.

Keep the existing runtime default. Prioritize a larger blinded test of restrained roles with more voices, definite personality failures and alternative interpretations. Include direct cross-role speaker comparisons. Missing continuity remains blocking for autonomous approval and non-blocking for director-assisted review.
