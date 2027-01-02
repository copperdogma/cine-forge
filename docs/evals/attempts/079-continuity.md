# 079 · Can the actor stay in character?

2027-01-01 · Codex GPT-6 · Stories 199 and 244 · audio-character-continuity · spec 4.10.5, 7 and 10

ADR-003 places character direction upstream. ADR-002 leaves rehearsal optional. No ADR specifies this native audio benchmark. A complete directed film is the eventual test. The runtime voice in speech.py is Gemini 3.8 Flash TTS. In 078 each engine had different lines. No previous controlled longitudinal evidence qualifies an engine. This is a screening baseline, never a production promotion. The local evidence from 075 and 078 shows judges can miss actor changes and infer absent emotions.

## Findings

Among 15 completed engines, only Eleven v4 (Sarah and George) cleared every check for both roles. Its eight renders cost USD 0.02312, averaging 1.14 seconds per call. Turbo maintained both voices and personalities, but its reserved performance split the judges on profile. Gemini Flash and Lite each cleared the open role. Eleven v4 is the first candidate for a director audition. No runtime change. Before adopting, invert the personalities on the same stock voices and audition longer scenes blind.

Both controls passed for each judge. Both listeners accepted vocal continuity on 25/30 roles and agreed on personality persistence on only 12/30 (six shared accepts and six shared rejects). Astra accepted eight personalities, Neon 17. The 18 disagreements include abstentions. The controls test an obvious speaker swap and an exact repeat, with intentionally incorrect dialogue for the middle beats. They provide no ground truth for personality. Treat disagreements as ambiguous and shared failures as model-wrong relative to the brief provisionally. No golden mismatch established. Qwen returned identical matched audio for one independent anchor pair. Keep that case flagged. The three preset controls (MiniMax, MAI and StepAudio) received text only. Grok, Voxtral and Eleven used inline cues. Full instruction routes received the character brief. These results measure the tested configurations.

Estimated successful generation USD 0.148258 including two partial Realtime samples, plus USD 1.237537 listening across 64 calls. Retained USD 0.34 in maximum reservations for three incomplete requests. Total upper exposure USD 1.726 of USD 5. The direct Voxtral 402 and both Realtime usage failures are transport holds. Failed Realtime payloads were unavailable for diagnosis. Subsequent code preserves sanitized usage diagnostics. All 88 routed generations have individual billing records and returned revisions. Google stateless synthesis and Grok lacked response IDs. Grok also lacked a returned revision. Evidence is advisory.

Run `PYTHONPATH=src .venv/bin/python benchmarks/scripts/reels079.py` for 30 local four-line reels. Playback uses the exact matched samples with 600 ms between clips. See the table below for each role.

## Predeclared design

Use stock voices for two adult characters on identical English lines. Each gets four independent calls spanning everyday speech, danger, relief and a fresh return to the opening. Fixed role, voice and generation settings. Reuse no audio across real cases. Maximum eight calls per engine, no automatic retries or tuning. Serial requests only with one USD 5 exposure ledger, excluding no paid calls. Stop a route at transport failure. Retain unknown exposure. No personal data. Native WAV handling, with one constant gain per clip. No model names, seller or stock voice names in listening prompts.

Candidates in order of availability on existing accounts include Gemini 3.8 Flash and Flash Lite TTS, GPT-Audio 1.5, Inworld TTS 2, Seed TTS 3, Qwen Audio 3.1 Plus, Eleven v4 and Turbo, Fish Drama 3 and S3 Pro if stock IDs resolve, Grok TTS, Voxtral Mini 3.1, GPT Realtime 2.1 and mini. Include MiniMax 2.8 HD, MAI Voice 2.1 and StepAudio 3 as limited preset controls. Freeze exact routes in the fixture. Prompt through native instructions or acting tags. Preset-only work measures attainable continuity without full direction. No ranking across unequal controls. No new accounts. Stop when the next call cannot be reserved.

GPT-6.3 Astra and Gemini 4 Neon independently listen to each four-take arc. Require both to affirm both voice and distinctive personality on both roles. Any uncertainty, disagreement, missing result or drift withholds clearance. Never average across a failure. Report accuracy of words, performance and technical quality separately. Require all dimensions before shortlisting. Test a swapped-voice negative and identical anchor repeat positive control. These checks cannot validate a personality judge against human taste. No automatic signoff. Same-provider bias possible on both sides. Test one preset per role, so an apparent success cannot isolate acting from casting. Future models must use the same lines, role notes and listener contracts, with fresh evidence IDs.

## Transport addendum before extension

Direct Mistral returned HTTP 402 on the first request. The configured OpenRouter speech catalog also offers the same Voxtral 3.1 voices. Qualify that separate route at USD 13 per million characters under the same cap, same inline emotion markers and no fallbacks. Preserve the direct failure. Both Realtime routes failed the usage contract on the second call. Keep the reservations for all three failures. Do not silently classify those arms as poor performances or resend them.

## Reading the baseline

Each role has four independent renders. The two actors use the same dialogue. The listeners hear the lines in sequence and get both possible personality descriptions without learning which one is intended. Voice asks whether the speaker sounds continuous. Personality asks whether a recognizable disposition persists. Fit asks whether each listener independently picked the requested disposition. The joint gate requires all three. Ready also requires believable changes in emotion and intact, correct dialogue across every recording. The complete engine screen requires both roles. Repeating identical audio in the opening and closing positions can be deterministic rendering or caching. Flag it and do not interpret it as evidence of fresh variation.

We use code for WAV validity, hashes, exact receipts, budgets, controls and the joint gate. A bounded text-only classifier has no listening evidence. The two audio models return bounded verdicts with short explanations. Their descriptions are hypotheses. No human ground truth for the generated performances exists here. The purpose is to focus review and compare future candidates. The two appraisals are separate model calls with different provider families, and each may favour its own generator. A role with any disagreement or uncertain vote remains ambiguous. Joint negative assessments are provisional model misses against the brief. Treat missing responses as transport gaps. All such holds block automatic signoff. None blocks assisted audition.

### Reproduction and extensions

- [Script and voices](../../../benchmarks/fixtures/cast079.json), [hosted voice IDs and rates](../../../benchmarks/fixtures/routes079.json), [listener prompt and schema](../../../benchmarks/fixtures/listen079.json). The original generator runs used cast079.py and routes079.py. The separate Voxtral route used the same two inline emotion cues as the direct adapter. Only stock audition material was sent. Raw provider returns and ledger live under local output/evals/audio079. The original response bytes retain their incoming encoding even though the local scratch filename has a WAV suffix. The retained listening set is decoded mono 24 kHz PCM WAV. Reported OpenRouter costs use the per-generation billing record, not the conservative per-byte estimate. Missing provider IDs or served revisions make the corresponding evidence provisional.
- Use the native runners for ordered audio. From the same checkout with receipts, run `PYTHONPATH=src .venv/bin/python benchmarks/scripts/report079.py` to verify the frozen report. The tracked result, per-listener evidence, audio and fixtures remain available without private receipts.
- For a future engine, use a new directory. Create eight isolated renders in role-major order, numbered `0-0.wav` through `0-3.wav`, then `1-0.wav` through `1-3.wav`. Use the exact role and corresponding beat from cast079.json, a single stock preset per role, and an independent request for the final anchor. Preserve the raw usage, submitted settings and source receipts privately. Write `source.json` with model, voices (two stock IDs), request_ids (eight distinct IDs in that order), generation_cost_usd and generation_config (a short description). Use no secrets. A provider with no IDs needs a separately documented receipt binding.
- Run `PYTHONPATH=src .venv/bin/python benchmarks/scripts/continuity_panel.py DIR --check` locally before any dispatch. It freezes file hashes and settings. Run the same command replacing `--check` with `--live` via the CineForge provider environment only after price and access qualification and budget approval under the evaluation workflow. This sends the eight clips to the two listeners. Omit both flags for offline replay. Retain the new score and its evidence under a new attempt. Recheck the listener controls before comparing changing judge versions. For a new release decision add voice-role crossover and unseen scenes.

### Sources

[OpenRouter speech API](https://openrouter.ai/docs/guides/overview/multimodal/tts), [live speech rates](https://openrouter.ai/api/v1/models?output_modalities=speech), [Google pricing](https://aistudio.google.com/docs/pricing), [OpenAI pricing](https://developers.openai.com/api/docs/pricing), [Grok](https://docs.grok.com/developers/model-capabilities/audio/text-to-speech), [Mistral](https://docs.mistral.ai/studio/audio/text-to-speech/emotion-tags). Speech catalog discovery is distinct from the default model list. The Fish voices are official presets. This benchmark makes no release licensing determination.

## Results by character

[Receipts, costs and both listeners’ evidence](../../../benchmarks/results/continuity079.json) · [Recordings](../../../benchmarks/fixtures/cast079)

Each pair shows Astra first and Neon second. **Y** means accept, **N** reject and **?** uncertain. Profile shows **R** for reserved, **O** for open and **?** for unclear. The role must be recognizable as directed. Ready requires two affirmative votes on every dimension and the correct profile twice. Any split or uncertainty is ambiguous. Two negative votes flag a provisional performance miss, subject to human review. Exact returns are marked with an asterisk.

| Engine | Role | Voice | Personality | Profile | Acting | Integrity | Ready |
|---|---|---|---|---|---|---|---|
| gemini-3.8-flash-tts | Reserved | Y? | Y? | R? | Y? | Y? | Hold |
| gemini-3.8-flash-tts | Open | YY | YY | OO | YY | YY | Yes |
| gpt-audio-1.5 | Reserved | N? | N? | R? | N? | Y? | Hold |
| gpt-audio-1.5 | Open | N? | N? | ?? | Y? | N? | Hold |
| gemini-3.8-flash-lite-tts | Reserved | ?N | NN | R? | NN | YY | Hold |
| gemini-3.8-flash-lite-tts | Open | YY | YY | OO | YY | YY | Yes |
| mistralai/voxtral-mini-tts-3-1 | Reserved | YY | NY | ?O | YY | YY | Hold |
| mistralai/voxtral-mini-tts-3-1 | Open | YY | NY | ?O | YY | YY | Hold |
| fish-audio/drama-3 | Reserved | YY | NY | RR | NY | YY | Hold |
| fish-audio/drama-3 | Open | YY | N? | RR | N? | YY | Hold |
| fish-audio/s3-pro | Reserved | YY | N? | R? | N? | YY | Hold |
| fish-audio/s3-pro | Open | YY | NY | ?? | YY | YY | Hold |
| inworld/inworld-tts-2 | Reserved | YY | N? | ?? | N? | YY | Hold |
| inworld/inworld-tts-2 | Open | Y? | Y? | OO | Y? | Y? | Hold |
| bytedance-seed/seed-tts-3-0 | Reserved | YY | NN | ?? | YY | YY | Hold |
| bytedance-seed/seed-tts-3-0 | Open | YY | NY | OO | NN | YY | Hold |
| qwen/qwen-audio-3.1-tts-plus | Reserved ∗ | YY | NY | ?O | YY | YY | Hold |
| qwen/qwen-audio-3.1-tts-plus | Open | YY | NY | ?O | ?Y | YY | Hold |
| elevenlabs/eleven-v4 | Reserved | YY | YY | RR | YY | YY | Yes |
| elevenlabs/eleven-v4 | Open | YY | YY | OO | YY | YY | Yes |
| elevenlabs/eleven-v4-turbo | Reserved | YY | YY | RO | YY | YY | Hold |
| elevenlabs/eleven-v4-turbo | Open | YY | YY | OO | YY | YY | Yes |
| minimax/speech-2.8-hd | Reserved | YY | NY | ?R | N? | YY | Hold |
| minimax/speech-2.8-hd | Open | YY | NN | ?R | NN | YY | Hold |
| microsoft/mai-voice-2.1 | Reserved | YY | NN | R? | NN | YY | Hold |
| microsoft/mai-voice-2.1 | Open | YY | NN | R? | NN | YY | Hold |
| stepfun/stepaudio-3-tts | Reserved | YY | NN | ?? | NN | YY | Hold |
| stepfun/stepaudio-3-tts | Open | YY | NY | ?O | NY | YY | Hold |
| grok | Reserved | YY | NY | ?O | YY | NY | Hold |
| grok | Open | YY | NY | RO | YY | YY | Hold |
