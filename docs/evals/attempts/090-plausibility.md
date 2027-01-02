# 090 · Where does interpretation become a missed direction?

2 January 2027 · GPT-6 Codex · Stories 199 and 244 · Advisory

[089](089-contexts.md) produced unanimous guided approvals. Measure each judge's willingness to accept variation and ability to catch actual violations. Retain [the listening guidelines](../voice-performance.md). Audience guesses and generation instructions cannot supply truth for this question.

## Protocol

Nine fresh lines, three per stock voice (Kore, Charon, Aoede), each rendered three ways with Gemini 3.8 Flash TTS. A separate text review suggested removing an urgent countdown and reducing suspense in the light line. Freeze words, cast voice, scene and public direction per set. Vary only the private cue. Include a restrained or alternative reading, a boundary case, and a deliberately divergent cue including flat readings where emotion is required. A cue may fail to produce its intended effect.

Freeze [the 089 rubric and assignments](../../../benchmarks/fixtures/perform090.json). Astra and Neon hear each performance independently with only the words, situation and public direction. One fresh medium-reasoning request per clip, 4096 output tokens. Neon shares a provider with the generator. Nine serial lanes, three for generation and six for listeners, each capped at USD 0.55. No semantic retries. All 27 renders and 54 reviews verified on replay. USD 0.567387 estimated.

Apply WAV validation and require both judges to clear dialogue and technical quality. Require two matching local transcripts ignoring case, punctuation and 7 versus seven. Use Whisper base.en and small.en, with medium.en for five disputed recordings. The transcription models are related. This is a conservative audition screen. Select one per scene and three per cue type, favoring direct disagreement then varied decisions. Shuffle locally. Hold back cues and responses until reveal. Never infer population error rates from this panel.

## Results · contains spoilers

| Private cue | Astra accepted | Neon accepted | Disagreed | Eligible |
|---|---:|---:|---:|---:|
| Variation | 9 | 8 | 1 | 8 |
| Boundary | 7 | 5 | 4 | 5 |
| Contrast | 6 | 2 | 4 | 8 |

All counts out of nine in each row. Both accepted technical quality on all 27. Six takes were withheld. Both judges identified repeated words or starts on three boundary takes (envelope, bus, train), failures of strict verbatim delivery even where a stumble could serve the scene. The disputed bus contrast and two meeting takes remain ambiguous on wording. Keep original evidence. These defects do not establish poor acting.

Six of the nine selected acting decisions split the judges. For instance, the same pitch lift on Friday sounded exasperated to Astra and cheerful to Neon. All apparent acting mismatches are ambiguous pending director labels. Report false accepts among director rejections, false rejects among director approvals, and abstentions separately. Treat a zero denominator as unknown. Distinguish disagreement from a technically bad recording. Unattended approval remains blocked. Assisted review is non-runtime-blocking.

## Replay

[Scores](../../../benchmarks/results/score090.json) · [Selected evidence](../../../benchmarks/results/listen090.json) · [Manifest](../../../benchmarks/results/perform090-manifest.json)

```sh
export PYTHONPATH=src
.venv/bin/python benchmarks/scripts/score090.py
.venv/bin/python benchmarks/scripts/room090.py build
.venv/bin/python benchmarks/scripts/room090.py serve
.venv/bin/python benchmarks/scripts/room090.py score
```

For full local receipt verification run `perform090.py LANE` for lanes 0, 1, 2 and repeat each with `--judge 0` and `--judge 1`. Fresh identities require new paths and a frozen contract, then the provider environment wrapper with `--live`. Transcribe with `transcribe089.py MODEL_DIR --round 090` and local pywhispercpp 1.5.3 using 16 kHz mono WAV. Record medium.en tie checks keyed by original WAV digest in adjudication090.json. Future listeners should use the frozen clips and independent human labels.

## Director calibration · 2027-01-02

[Blind revision 82](../../../benchmarks/results/perform090-director.json) preserved three Yes, four No and two Unsure by WAV hash, without notes or order. Neon matched 5/7 decisive judgments, accepted 1/4 director rejections and rejected 1/3 approvals. Astra matched 4/7, accepted 3/4 rejections and rejected 0/3 approvals. Neon also matched 3/5 decisive disagreements. Uncertain welcome and bus readings remain ambiguous. Both judges passed the bus despite the director questioning whether speed communicated urgency.

Classify the following as model-wrong against this director, with general taste unresolved. Astra accepted excitement as frustration, mechanical reading as grief and melancholy as suppressed laughter. Neon accepted polite confirmation as delight and rejected the light upstairs for lacking a turn the director accepted. The director rejected all three contrast readings. Do not treat private cue types as labels on other clips. Neon is the better provisional fit for a director who weighs false accepts more heavily. Assisted review remains available. No automatic rejection or adoption. Confirm on fresh, unselected cases including joint rejections. Six of nine were chosen from judge disagreements.
