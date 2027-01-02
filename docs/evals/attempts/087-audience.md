# 087 · Listener recognition after screening the words

2 January 2027 · Stories 199 and 244 · Advisory

## Why repeat 086?

The director stopped after three ratings. An invitation to sit together suggested a child, and waiting for someone to arrive suggested a deathbed conversation. The same writing problem had surfaced with sarcasm. Even though every line was assigned equally to all four listeners, a line can still steer perception toward one listener throughout a quartet. Classify 086 **golden-wrong** for isolating delivery. Retain its original measurements for audit only. Do not pool them or the partial ratings with this round.

## Before recording

Two independent agent reviewers read the alternatives in opposite orders with the listener menu and no audio, assignments or previous discussion. Each also saw a different prior line. Both found a possible preferred audience in their prior example, with one reviewer hearing the upcoming talk as disciplinary. Both flagged a two-cup description as a possible grounding exercise for a child. Discard it. Avoid the bridge description because it could be read as directions. Freeze these three unassigned observations where neither reviewer preferred an audience.

- The window was open when I came in. The curtains were moving a little.
- The rain stopped about ten minutes ago. The steps are still wet.
- The paint on the door is green. It looks almost black from here.

A reviewer noted that the window could sound ominous depending on performance and that wet steps could carry a practical warning. This small screen cannot establish neutrality for a human listener. Preserve any remaining associations. Report if every delivery of one line leads to the same answer.

## Contract and replay

Repeat the [086 design](086-audience.md#frozen-design) with fresh media. Three fixed stock voices, four assignments per line, moderate sadness, identical scripts within each quartet. Same frozen judging prompt and options, identical order of assignments, fresh random blind order in a separate local room. Same family bias for Neon on Flash. No model selection. Separate assigned target, blind perception and uncertainty. One serial ledger capped at USD 5. Recheck billing without regenerating. A transient HTTP 503 audio processing failure without a verdict permits one identical replacement per failed request while retaining its original reservation. Never retry semantic answers.

```sh
export PYTHONPATH=src
.venv/bin/python benchmarks/scripts/score086.py --round 087
# Verify full local provider receipts when present
.venv/bin/python benchmarks/scripts/audience086.py --round 087
.venv/bin/python benchmarks/scripts/room086.py build --round 087
.venv/bin/python benchmarks/scripts/room086.py serve --round 087
.venv/bin/python benchmarks/scripts/room086.py score --round 087
```

For initial generation use the repository provider wrapper with `audience086.py --round 087 --live`. Existing receipts are verified, never regenerated. New scored runs require separate identities. [Manifest](../../../benchmarks/results/audience087-manifest.json) · [Recordings and calls](../../../benchmarks/results/perform087.json) · [Reviews](../../../benchmarks/results/listen087.json)

## Dialogue integrity amendment before human review

During the run some durations were roughly double the others. Local Whisper base.en and small.en transcribed all 12 WAVs identically, including three repeats. These are related models, with duration evidence corroborating each repeat. See [transcripts keyed by WAV hash](../../../benchmarks/results/transcripts087.json). Ignore punctuation, case and 10 versus ten. Both Eleven employee clips repeated the entire line and Sarah's parent clip repeated the first sentence. Classify these **model-wrong** on dialogue integrity, blocking unattended use. Keep all 12 original generation and judge records. No recuts, replacements or extra semantic attempts.

Override the planned omission list for human review. Use every intact take (3 Daniel, 2 Sarah, 4 Kore). Apply the same inclusion rule to both judges regardless of answer. The original summary includes all 12 as a diagnostic. The registry reports conditional recovery over nine, alongside integrity 9/12. The uneven listener distribution and few examples preclude model rankings. The nine human clips represent the entire clean subset.

## Results

12 unique WAVs and 24/24 verified structured answers. On the nine intact takes both recovered the intended listener on 0/9. The two choices differed on 3/9. USD 0.447186 including router billing and usage-based estimates, ledger exposure USD 0.448626. Mean listening latency and cost are in the registry.

| Listener | Exact | Other audience | Unsure |
|---|---:|---:|---:|
| Astra | 2 | 1 | 6 |
| Neon | 0 | 0 | 9 |

| Intended | Astra | Neon |
|---|---|---|
| employee | parent | unsure |
| friend | unsure | unsure |
| child | unsure | unsure |
| child | unsure | unsure |
| child | child | unsure |
| friend | unsure | unsure |
| parent | unsure | unsure |
| friend | friend | unsure |
| parent | unsure | unsure |

All misses and abstentions are **ambiguous** for cause. Automatic enforcement remains runtime-blocking. Assisted review is non-runtime-blocking. No label changes, model selection or rollout.

## Director calibration · 2027-01-02

[Blind revision 17](../../../benchmarks/results/perform087-director.json) contains nine decisive answers keyed by WAV digest. The director recovered 6/9 intended listeners, including both parents, two of three friends, two of three children and zero of one employee. The director used three different labels across the four readings of the green door. The words alone did not determine a single choice.

| Listener | Agreed with director | Disagreed | Abstained |
|---|---:|---:|---:|
| Astra | 2 | 1 | 6 |
| Neon | 0 | 0 | 9 |

On the green door, Astra and the director heard a parent on the employee take. Astra heard the intended friend where the director heard an employee. Both heard the intended child. On the window, the director heard a parent on the child take while both judges abstained. Classify perceptual conflicts as ambiguous. The director's preference is authoritative for this production. Separate agreement from target recovery. Abstention limits autonomous use, with assisted review available. Before changing models compare the frozen prompt to an independent best guess plus uncertainty on these same clips. No new inference or defaults.
