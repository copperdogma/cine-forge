# Designing voice performance evals

[Frozen audio baselines and offline replay](audio-baselines.md) cover attempts 072–090, including blind director ratings and limits on automated decisions.

**Keep the instruction, what came through, and what the director wants as three separate observations.** In [085](attempts/085-misses.md), the generator was asked to blame a child, both judges heard tenderness and the director was unsure whom the speaker was addressing. The alternate instruction made this a useful challenge. It supplied no ground truth about what was audible.

## Write a playable scene

- Read the line silently. Could the words alone give away the answer? Sarcastic writing can sound sarcastic even when spoken warmly. Use everyday dialogue that supports several interpretations. Save deliberate conflicts between words and tone for a separate test.
- **Screen the actual choices against the words before synthesis.** Give independent readers the text, the answer menu and no target. Ask which options the words favor or rule out, including through implication. An offer of comfort, an anticipated arrival or a shared memory can imply a relationship without naming anyone. Replace loaded lines and record the rejected cues. Balancing the same words across all targets leaves these associations intact. See [087](attempts/087-audience.md).
- Change one thing within each set. To test whom the actor is addressing, hold the words, voice, emotion and intensity steady. Change only the listener in the actor's brief. Ask “Who are they speaking to?” before revealing the brief. Vary voices and lines across sets so listeners cannot learn a shortcut.
- **Check the rendered words too.** Compare each transcript to the line before listening tests. Keep repetitions, omissions and spoken directions in the generator failure count. Exclude corrupted dialogue from delivery comparisons and report any resulting imbalance. Require evidence for a mismatch because transcription can also fail.
- Give the actor enough room for a turn. A twelve-word line may support one clear beat. Use longer speech for a transition and ask where it happened.
- **Moderate emotion is often right for the scene.** Reserve strong sadness approaching tears for rare dramatic moments that earn it. Test extreme range separately. If the brief requested strong sadness and listeners heard moderate sadness, retain the intensity mismatch. The reading may still be convincing and worth keeping. A flat delivery where the scene needs emotion can be an acting failure.

## Ask one question at a time

Use short, varied, nine-card blind rounds as in [084](attempts/084-separated.md). Hide model names, directions for recognition tasks and other listeners' votes. Allow **Unsure**, optional notes and corrections. Preserve the blind snapshot and distinguish later edits. Keep private comments and order local.

| Question | What to preserve |
|---|---|
| What do you hear? | Allow several emotions with a strength for each. Report recognition separately from exact strength. |
| Is this the same character? | Track perceived voice and personality continuity separately from preset identity. Include same-voice and similar-sounding switched controls. |
| Did the direction land? | Reveal the brief for this task. A measured speed change can be inaudible. Ask about the requested effect. Check the judge’s evidence separately from its verdict. |
| Would you keep it? | Rate each take independently with Keep or Reject before choosing a favourite. Allow multiple keeps or rejection of all. A changed vote can signal a borderline take or a shift in taste. |

## Compare future models fairly

Freeze judge responses before director review. Sample disagreements, deliberate misses and randomly selected joint approvals. Report abstentions and decisive counts separately. An enriched panel helps diagnose errors but cannot estimate routine accuracy. Track accepted failures separately from unnecessary retries.

For new **judges**, replay the same recordings identified by digest and compare against blind human perceptions. For new **generators**, rerender the same scripts and briefs and collect fresh labels. Judge agreement with a hidden instruction measures how often that instruction was recovered. When a listener disagrees, the cause may lie in the acting, the listener or the ambiguity of the scene. Keep these cases open until evidence distinguishes them.

For a concrete single-question implementation, see [087 · Who are they speaking to?](attempts/087-audience.md). It separates blind audience recognition from scene approval.

## Production decisions and listener recognition

[089](attempts/089-contexts.md) keeps three production checks separate. Verify exact dialogue, check technical integrity, then ask whether the acting is a reasonable interpretation of the full brief. A warm read may convey dry sarcasm. A quiet delivery can work for either a frightened child or a dying parent. Preserve credible alternatives for the director. Flag a clear contradiction, such as a flat reading when audible emotion is essential. Record uncertainty when cues are inconclusive.

Keep both blind measures for audience comparisons. Ask for the best guess, then independently collect a probability distribution over the alternatives. Report exact recognition, ties and probability mass separately from brief-aware plausibility and director preference. Never reject a performance solely because the listener guessed another audience or two judges agreed on a different interpretation.

[090 · Acting plausibility](attempts/090-plausibility.md) tests the cutoff explicitly. Show the situation and required effect. Hide private acting cues and judge answers. Ask whether the reading reasonably serves that scene. Score a false acceptance against the director’s No, an unnecessary rejection against Yes, and uncertainty separately. Preserve blind answers before discussion. Check both positive and negative controls. An actor prompted to miss may still deliver a valid reading.
