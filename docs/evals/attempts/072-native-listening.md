# 072 · Can a listener catch an incorrect voice retake?

1 January 2027 · Stories [199](../../stories/story-199-casting-table-read-reference-loop.md) and [244](../../stories/story-244-directed-radio-play.md) · [protocol](../audio-understanding.md) · [receipts and scoring](../../../benchmarks/results/audio-understanding-20270101.json)

## Fixed decision

There was no native audio judge or eligible score. One serial, uncached pass used the same anonymous WAVs, instructions, exact answer key and short evidence requirement. The first two requests used a second of digital zero as a transport control. They were excluded from the numerical score and considered during evidence review. No external judge saw the answer key. Human voice-only votes determine the labels. Source files, sample transforms and independent playback determine the edit checks. One item per emotion and five intentionally bad retakes cannot bound production error rates. Six speakers confound voice and emotion. False accepts here mean accepting a deliberately bad edit.

Use exact standard endpoints. [Gemini Carbon](https://aistudio.google.com/docs/models/gemini-4-carbon), [Neon](https://aistudio.google.com/docs/models/gemini-4-neon) and [3.8 Flash](https://aistudio.google.com/docs/models/gemini-3.8-flash) used native generateContent, schema, medium thinking and 4096 total output. [Astra](https://developers.openai.com/api/docs/guides/audio-understanding) used Responses, medium reasoning, 4096 output and strict JSON. [GPT-Audio 1.5](https://developers.openai.com/api/docs/models/gpt-audio-1.5) used text-only Chat Completions output and prompted JSON at 512 tokens because schema enforcement was unavailable. No sampling overrides, tools or fallback. Access and parity probes used the same direct adapter. No prompt tuning or retries. No private production material. Provider data terms apply.

Each request reserves a conservative maximum before sending. Budget USD 5 shared with generation and verification. Use [Google standard rates](https://aistudio.google.com/docs/pricing) and [OpenAI rates](https://developers.openai.com/api/docs/pricing), without cache discounts. The results retain exact identity, provider IDs, usage, receipt hashes, and charged-token estimates. Raw receipts are local in output/evals/audio199. The base SHA plus input hashes identify the uncommitted benchmark. Use the native runner for this system check to retain audio ordering and provider usage.

## Evidence review

All listed exact-answer disagreements are **model-wrong** against the frozen labels or the known edits. This class describes end-to-end provider behavior. The experiment cannot separate provider normalization from model perception. No label was changed. Performance interpretation outside these examples remains ambiguous. Failures block automated listening authority. They do not block local auditions.

- **Astra** called sad and disgust neutral (voice-2 and voice-5), missed the doubled amplitude (pair-3) and accepted a different actor as the original (pair-4, recordings 1015 and 1023). Its estimates of pitch direction and the added pause agreed with the edits.
- **Carbon** called neutral sad and disgust happy (voice-1 and voice-5). It rejected the intended pitch lift as unchanged (pair-0). Its speaker change decision was right but the gender explanation was unsupported. Both silent probes were correctly rejected with invented descriptions of vocalizations.
- **Neon** missed the doubled amplitude (pair-3). It described faint noise on exact silence, but correctly found no words. The pitch overshoot, gain foil, speaker switch, incorrect hour and unchanged pause were rejected with directly relevant reasons. Independent playback confirmed that the quiet sad reading, the clipped delivery of disgust and the energetic happy reading share the words. Use Neon for a small advisory trial. Keep gain and silence in code.
- **GPT-Audio 1.5** declined the first probe in plain text. Its contract failed. Listening quality remains unmeasured.

The [pitch estimator](../../../src/cine_forge/ai/voice_pitch.py) measured +1.94 and +11.59 semitones on intended +2 and +12 controls, and no material pitch movement on the gain-only copy. These examples informed tuning. Irregular voices can cause octave errors. The octave-up test simulates a gross overshoot, not a recording of screaming.

- **3.8 Flash** heard dialogue on both silent probes. It called sad neutral and disgust sad (voice-2, voice-5), missed the small pitch rise and the gain change (pair-0, pair-3), accepted a different actor (pair-4) and missed the longer gap (pair-9). Model-wrong. Its first emotion explanation misplaced the intake of breath.

| Listener | Emotion | Retakes | Bad takes accepted | Good takes rejected | Mean seconds | USD including probes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Neon | 6/6 | 9/10 | 0/5 | 1/5 | 8.33 | 0.139911 |
| Carbon | 4/6 | 9/10 | 0/5 | 1/5 | 7.70 | 0.075628 |
| Astra 6.3 | 4/6 | 8/10 | 1/5 | 1/5 | 2.64 | 0.078288 |
| 3.8 Flash | 4/6 | 6/10 | 1/5 | 3/5 | 8.11 | 0.036597 |
| GPT-Audio 1.5 | — | — | — | — | 2.25 probe | 0.000930 |

Latency excludes probes for completed arms. Four listeners returned all 16 schema-valid decisions. Each sentence was judged against the fixed key and the stated reasons were inspected separately. Receipt checks were tightened after the run to reparse every raw response and bind it to the exact request and cost. The saved original hashes and an offline replay produced identical scores. No new inference was needed. Unknown case IDs cannot replace missing answers.

## Trial transport findings

The [Google stateless option](https://aistudio.google.com/docs/interactions-overview#data-storage-retention) returned completed audio and exact model identity without interaction IDs. Keep storage off. Missing IDs remain explicit in the diagnostic record. No provider promotion can rely on this incomplete provenance. The OpenAI WAVs had two streaming length sentinels. The adapter resolves those two lengths only for the observed mono PCM layout, preserving every PCM byte. [FFmpeg's WAV documentation](https://ffmpeg.org/ffmpeg-formats.html#WAV) warns that blindly reading to EOF can decode trailing metadata as sound. Never apply that to the Google WAVs which carry trailing provenance. First recordings recovered offline, no duplicate generation.

## Generator trial

[Machine-readable trial](../../../benchmarks/results/voice-trial-20270101.json) · [generation and blind comparison](../../../benchmarks/scripts/voice_trial.py) · [offline measurement](../../../benchmarks/scripts/report_voice_trial.py)

Each generator received the original line “Of course. I can wait another five minutes.” with neutral, slightly higher (+2 semitones) and polite but irritated directions. One fresh generation per instruction, no prior audio conditioning. Google used Kore, OpenAI Alloy. This is a test of direction from text, not a test of editing an existing waveform. The reference was available to the listeners only. Both received the WAVs in reference-first order without generator names. All nine passed the signal checks. Each was played back independently. No independent human rating of these synthetic takes exists.

| Model | Neutral → higher median Hz | Shift | Neutral → higher LUFS | Neon / Astra pitch | Irritation |
| --- | ---: | ---: | ---: | --- | --- |
| Gemini 3.8 Flash TTS | 144.27 → 218.78 | +7.21 | −15.6 → −15.7 | accept / accept | Both accepted. Breath before “five minutes” and an emphatic finish. Duration grew from 2.61 to 4.20 seconds. |
| GPT-Audio 1.5 | 143.33 → 150.43 | +0.84 | −21.7 → −21.4 | accept / reject | Both rejected. Lower, rougher delivery and uneven articulation at the end. |
| Gemini 3.8 Flash-Lite TTS | 147.62 → 166.26 | +2.06 | −17.5 → −15.8 | accept / accept | Both accepted. Stretched “course” and a pause. Median pitch also moved +4.87 semitones on this emotional take. |

**Model-wrong on magnitude** for both listeners' acceptance of the Flash pitch jump against a +2 target. The change is audible and the median moved substantially more than requested. The median measures voiced frames across two different performances. It cannot establish a constant pitch interval on every syllable. **Ambiguous** on GPT-Audio pitch. The increase was small overall, with uneven articulation around “five”. Neon overstates numerical precision and Astra notes local downward movement. Neither establishes a uniform interval. **Ambiguous** on restrained irritation for all three. The OpenAI change in perceived voice is concerning, but Neon's categorical gender claim is unsupported. The Flash take's pause risks breaking timing, and Lite sounds more pointed than neutral. Those editorial preferences need director judgment. No evidence of a golden error.

**Use Neon as a second opinion.** A pitch or gain request should also use acoustic measurements. Hold contradictory or uncertain results for review. All five deliberately wrong retakes caught by Neon still left a false acceptance in generated speech. Same-provider bias, divergent stock voices, missing Google interaction IDs, one line and no independent human panel prevent provider selection. No automatic regeneration or default change. Test more speakers, preserved lines and held-out scenes before release. The next experiment should jointly check blind acting judgments, speaker consistency and timing against listeners, with a hard budget on retries.

Estimated cost was USD 0.331354 for the pilot including probes plus 0.108552 for nine generations and twelve reviews. Total approximately USD 0.44. One unsuccessful structured probe retained the larger conservative reservation in the local ledger. No production dialogue or personal voice was sent.
