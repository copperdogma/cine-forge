# Scout 025 — Casting and directed performance

**Scouted** 2027-01-01 · Stories [199](../stories/story-199-casting-table-read-reference-loop.md) and [244](../stories/story-244-directed-radio-play.md). Research complete. Listening and production qualification tracked separately.

## Findings

1. **Keep performances independently editable.** [ZONOS3-Small's studio and other open implementations](../research/story-199-open-speech.md) provide concrete examples of conditioning a new take on selected earlier turns. Store the source line, actor, reference versions and performance direction separately. Compare revisions by changing just one clip and verifying the other actor's audio hash.
2. **Try both continuous and isolated dialogue.** [Hosted provider research](../research/story-199-hosted-speech.md) identifies Gradium separated streams and Gemini paired speech. A pair mixed down to one file is a chemistry reference. Never promise isolated editing of that recording without stems.
3. **Treat a release as a lead.** [X searches](../research/story-199-x-signals.md) surfaced timing control and dialogue editing candidates including Qwen Audio 4 and Fish Drama 3. Recheck endpoint access, price and permission at trial time.
4. **Reuse the local rehearsal lessons.** [Local inventory](../research/story-199-local-speech.md) confirms VoxCPM2 and archived accelerated speech experiments. Word errors matter even when the take sounds natural. No personal voices were transferred.
5. **Qualify independent listeners first.** [Models](../research/audio-understanding-models.md) and [listening methods](../research/audio-understanding-methods.md) inform a matched-text panel and verifiable pitch, gain, voice, wording and timing controls. Verify measured changes separately from performance judgment.

## Approved

- Adopt 1 for immutable take selection, 4 for local recording permission and 5 for the first native listening evaluation. Prioritize the director's approved choices.
- Leave continuous versus isolated chemistry as a Story 244 test. Hold provider selection pending measured results.

## Skipped

No local installs, personal voice cloning or automatic provider promotion. The catalog did not establish access to every leading voice. The configured Voxtral 3.1 route lacks the requested free-form direction at launch. Legacy OpenAI mini TTS is [scheduled for shutdown](https://developers.openai.com/api/docs/deprecations).

## Verification and evidence

Direct catalog checks found Gemini 3.8 Flash TTS and Lite, GPT-Audio 1.5, Voxtral Mini TTS 3.1 and audio-input flagships. See the [native listening protocol](../evals/audio-understanding.md) for the distinction between valid transport, measurable control and dramatic judgment. The [casting service](../../src/cine_forge/services/casting.py) keeps chosen performances separate from cast defaults.
