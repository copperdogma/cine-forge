# 089 · Audience, emotional context and plausible acting

2 January 2027 · Codex GPT-6 · Stories 199 and 244

[088](088-audience-prompts.md) yielded seven forced parent guesses per judge while holding sadness constant. Here one adult preset (Kore, Gemini 3.8 Flash TTS) reads one [screened](087-audience.md) line twelve times. The only changes are neutral conversational, moderately sad or warm cheerful direction crossed with child, friend, employee and parent. One draw per condition. No private material or personal ratings sent.

## Distinct questions

1. Did the actor say the line once as written? Run two local Whisper models and ask both listeners about script integrity. Normalize punctuation and case. Resolve any disagreement separately.
2. Is the recording intact? Reuse WAV validation for silence, truncation, hard clipping and sustained pure tones plus two listeners for audible faults. No controlled defect set here, so clean ratings cannot establish fault detection sensitivity.
3. Can the performance reasonably fit the direction? In an independent request give the judges the line and full direction. Accept an interpretation even if another relationship fits too. Preserve any doubts and differences rather than overwriting the director's judgment.

Keep **both** blind 088 methods permanently. One forced choice measures which relationship comes across most readily. A separate distribution retains alternative readings. A tied top gets no exact-match credit. Reject invalid percentage sums as a contract fault. Neither is a gate for plausible acting. Judge consensus is advisory. Test subtle choices against people, especially before rejecting plausible variations.

## Protocol

[Contract](../../../benchmarks/fixtures/audience089.json) and [case evidence](../../../benchmarks/results/listen089.json). Isolated medium reasoning, 4096 output tokens, one WAV per request. Same arms for Astra and Neon, with Neon's same-provider bias on all clips. Fresh calls, one serial process per judge and task, USD 0.65 per process and USD 1.10 for generation. No semantic retries. Full matrix for machine results. For the audition require two matching transcripts and two passing words and technical verdicts, then choose the first subset in frozen generation order with three per context and two or three per listener. Do not inspect guesses or plausibility scores for sampling. Preserve hidden order and original answers locally. Repeated text is intentional. No population or adoption claims.

## Replay

```sh
export PYTHONPATH=src
.venv/bin/python benchmarks/scripts/score089.py
.venv/bin/python benchmarks/scripts/room086.py build --round 089
.venv/bin/python benchmarks/scripts/room086.py serve --round 089
.venv/bin/python benchmarks/scripts/room086.py score --round 089
# Full local receipt replay
.venv/bin/python benchmarks/scripts/audience089.py generate
for arm in forced probability quality; do
  for judge in 0 1; do
    .venv/bin/python benchmarks/scripts/audience089.py "$arm" --judge "$judge"
  done
done
```

For fresh experiments reserve distinct identities first. Generation and listening used the provider environment wrapper and `--live`. The local transcription helper `benchmarks/scripts/transcribe089.py MODEL_DIR` used ffmpeg and pywhispercpp 1.5.3 with ggml-base.en.bin and ggml-small.en.bin. [Manifest](../../../benchmarks/results/audience089-manifest.json) · [Summary](../../../benchmarks/results/score089.json).

## Results · spoiler details

All 12 fresh renders passed the WAV checks. All 72 listener responses verified on replay. USD 0.892942 estimated including synthesis. Both judges accepted words, technical quality and plausible direction on all twelve. The base.en transcript omitted the initial article on warm child while small.en and both listeners retained it. **Ambiguous**, excluded from human sampling, no claim of a dropped word. The other 11 passed both transcripts. No known negative controls, so the all-accept result cannot validate sensitivity.

| Context | Astra forced | Astra probability leader | Neon forced | Neon probability leader |
|---|---:|---:|---:|---:|
| Neutral | 2/4 | 2/4 | 1/4 | 1/4 |
| Sad | 3/4 | 3/4 | 3/4 | 3/4 |
| Warm | 2/4 | 2/4 | 2/4 | 2/4 |
| All | 7/12 | 7/12 | 6/12 | 6/12 |

Both forced listeners picked parent only under sadness. Neither picked employee under any direction. Mean probability on the assigned audience was 34.2% for Astra and 32.8% for Neon. Every alternate reading is an exact recognition miss with **ambiguous** cause. A plausible scene can support multiple audiences. Assisted audition is non-runtime-blocking. Automatic rejection based on these guesses remains blocked. Compare against director responses before inferring recognizability, then test clear negative controls separately.

## Director calibration · 2027-01-02

[Blind revision 18](../../../benchmarks/results/perform089-director.json) contains nine decisive ratings keyed by recording digest. Each judge's probability leader agreed with its forced answer on all nine. No tie. The director matched 5/9 instructions. Compare separate denominators below.

| Context | Director vs brief | Astra vs director | Neon vs director |
|---|---:|---:|---:|
| Neutral | 2/3 | 1/3 | 0/3 |
| Sad | 2/3 | 2/3 | 2/3 |
| Warm | 1/3 | 2/3 | 3/3 |
| Total | 5/9 | 5/9 | 5/9 |

Forced agreement stayed at 5/9 for each judge compared with 088. Probability assigned to the director answer increased from 35.3% to 43.8% for Astra (Brier 0.6282 to 0.5342) and 33.9% to 39.6% for Neon (0.6668 to 0.6095). The old and new panels have different lines, voices and audience mixes. These descriptive changes cannot establish causation.

The director heard friend on all three warm clips, as did Neon. Only one was directed to a friend. All three listeners heard friend on warm parent. On neutral employee only the director recovered the intended audience. Both judges chose friend instead. These differences are ambiguous for performance quality. The brief-aware judges accepted every clip, so sensitivity to clear violations remains untested. Preserve the three separate checks and prioritize clear off-brief controls in a future trial.
