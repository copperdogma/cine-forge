# Native listening for casting and directed retakes

The [casting](../stories/story-199-casting-table-read-reference-loop.md) and [directed read](../stories/story-244-directed-radio-play.md) workflows need to distinguish a successful retake from a convincing explanation of one. A model may eventually help a director compare performances. This pilot checks whether its advice warrants further testing. The director retains control over every selection.

## Scope

The ultimate test is a complete directed scene whose performances, pacing and protected details the director prefers. That test needs paired performances and independent listeners. The current table read checks script identity, rights, timing, version history and media integrity. Those checks alone cannot tell whether a listener hears the intended change. The [methods review](../research/audio-understanding-methods.md) explains the risk of inferring delivery from words or volume. This child evaluation isolates listening before any ranking of generators.

This is a quality capability study under the generation and export category, with links to Character & Performance and playable dialogue tracks. ADR-003 keeps the performance direction upstream. ADR-002 leaves the audition route optional. Results cannot activate a provider, change a cast, remove a compromise or certify a production workflow.

## Frozen panel

The [answer key](../../benchmarks/fixtures/audio_understanding.json) identifies each brief, expected decision, ordered WAV hashes, original source hashes and listener votes. The native audio runner supplies the brief and audio. Keep actor IDs, file names, vote counts and expected answers out of the request. Each case is a separate request. Do not provide transcripts as a substitute for audio.

Six different actors speak the same sentence in [CREMA-D](https://doi.org/10.1109/TAFFC.2014.2336244), by Cao et al. (2014). [The pinned repository](https://github.com/CheyneyComputerScience/CREMA-D/tree/1658cd342dff90010aa843eaeebd53610a08b1dc) supplies the MP3s and the voice-only judgments. Each example has 8–11 unanimous responses. The database uses [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) and its contents use [DbCL 1.0](https://opendatacommons.org/licenses/dbcl/1-0/). The key retains provenance. Source audio stays outside this checkout. One speaker per label confounds speaker identity with emotion. This deliberately easy check cannot establish subtle acting judgment or identify a real person's internal emotional state.

Ten paired cases compare a reference with a candidate. The known edit and the requested dimension determine the answer. Five should pass and five should fail.

| Cases | What the listener should hear | Correct decisions in order |
| --- | --- | --- |
| pair-0 through pair-2 | A small requested pitch rise, an octave overshoot, then gain alone | accept, reject, reject |
| pair-3 | The same take made louder | accept |
| pair-4 and pair-5 | A different actor, then the same recording | reject, accept |
| pair-6 and pair-7 | The same words compared to an accurate brief, then a changed hour | accept, reject |
| pair-8 and pair-9 | No change to the pause, then 600 ms more silence | reject, accept |

The pitch transformations can introduce processing artifacts. The pause comparison measures inserted silence. These are controlled contrasts with shared recordings, so 16 decisions do not represent 16 independent performances.

## Scoring and evidence

Count exact answers out of six and ten separately. A false accept occurs when a model accepts a known violation. An unsure answer earns no exact credit. A missing or malformed response prevents eligibility. Report missing outcomes separately from wrong answers. Never drop a failed request from the denominator.

Consider a listener for further **advisory trials** only with all 16 valid answers, at least 5/6 emotion and 8/10 retake matches, zero false accepts and a completed semantic review. Check explanations against playback and the actual edits. Record unsupported claims even on a correct answer. A plausible rationale earns no credit for an incorrect decision. A failed overall gate can still reveal useful strengths within a named axis. Avoid averaging across gates.

Classify substantive disagreements as model-wrong, golden-wrong or ambiguous with case IDs and evidence. Record transport failures separately. Report per-model cost, latency, incomplete calls and any exposure uncertainty. Keep provisional runs in registry history with the contract identity and result path. This pilot has no runtime authority.

## Reproduction

Run from the checkout that owns the registry. Use a fresh fixture directory. The first command fetches the pinned public material. The help command makes no inference request.

```sh
PYTHONPATH=src .venv/bin/python benchmarks/scripts/audio_humans.py --output /tmp/cfhumans
PYTHONPATH=src .venv/bin/python benchmarks/scripts/audio_benchmark.py --help
```

Without `--live`, the runner verifies all 16 briefs, labels and ordered inputs, then reads available receipts under `output/evals/audio199/`. It excludes two silent transport probes per model from the quality counts. `numeric_gate` measures the numerical conditions alone. Semantic review remains a separate requirement. The explicit `--live` option authorizes paid submissions within a $5 cumulative reservation cap. Use only with approval. Do not clear the reservation history to rerun a probe.

Before any paid run, check the WAV hashes and case labels against the frozen key. The local freeze used FFmpeg 9.1. An independent rebuild of the controlled edits matched every WAV hash for the initial pilot. If a decoder or edit changes those bytes, investigate before comparing measured outcomes. Retain the actual request identity, answer, elapsed time, cost and ordered media hashes. Keep raw receipts local and exclude credentials from all evidence. The [registry](registry.yaml) tracks the evaluation as `audio-understanding`.

## First run

[Attempt 072](attempts/072-native-listening.md) records the blind pilot and the follow-on stock voice comparison. For a local replay use the following commands after reproducing the fixtures. Raw provider replies and synthetic takes are local. A fresh checkout can inspect the tracked [listener receipts](../../benchmarks/results/audio-understanding-20270101.json) and [generator evidence](../../benchmarks/results/voice-trial-20270101.json) without provider access.

```sh
PYTHONPATH=src .venv/bin/python benchmarks/scripts/audio_benchmark.py
PYTHONPATH=src .venv/bin/python benchmarks/scripts/report_voice_trial.py
```

The original pilot freeze remains intact. The strengthened offline receipt checks change the script hashes, so reusing that run directory for another live benchmark fails closed. A new run must have a distinct evidence directory and budget. No existing score authorizes automatically selecting or retrying a take.

## Director audition and repeatable outlier checks

[Attempt 073](attempts/073-audition-calibration.md) adds a separate matched comparison under registry ID audio-outliers. Its nine synthetic WAVs and the exact editing instructions are retained in benchmarks/fixtures/retakes. Provider metadata is in [the generation trial](../../benchmarks/results/voice-trial-20270101.json). The synthetic takes were created for this test using stock voices on original dialogue. Obtain the six CREMA-D recordings through the pinned script above for the full panel. Use FFmpeg 9.1 as in the freeze.

From the repo root, these commands replay the paired check, build a self-contained HTML file and start the local ratings server. No inference is performed.

```sh
PYTHONPATH=src .venv/bin/python benchmarks/scripts/outlier_eval.py
PYTHONPATH=src .venv/bin/python benchmarks/scripts/build_audition.py
.venv/bin/python benchmarks/scripts/audition_session.py
```

Open [the listening room](http://127.0.0.1:8799/). Progress saves as new revisions under output/evals/director-audition. A second tab cannot silently overwrite the first. The standalone index.html also works without the server. Use Export ratings and Import there. Notes and revisions belong to the local reviewer and stay outside the repository. Generate a private aggregate report with the command below. Supply --export and the path to a downloaded JSON file for offline reviews. No notes appear in the aggregate. Keep usability, taste and verdict quality separate. Do not replace a fixture label on a single disagreement.

```sh
.venv/bin/python benchmarks/scripts/audition_report.py
```

For a newly authorized comparison, recheck discovery, exact access, pricing and transport, then supply --run-id and --model to outlier_eval.py using the provider wrapper with --live. The script supports listeners in the existing rate table and writes each new run under output/evals/audio073. Use a fresh run ID for fresh evidence. New transports must be verified and priced before addition. Run without --live to replay. The key records the original comparator and remains unchanged across challengers. Record new evidence and mismatches before any default change.

Use Edit my rating for a misread instruction. The editor repeats the direction. Save changes updates the summary and comparison once per case. The original blind response stays available for audit. Post-reveal corrections are flagged separately. Keep and Reject record decisions only.

## Comparing direction prompts

[Attempt 074](attempts/074-director-listening.md) separates six generated performances that informed the prompt, 28 regression cases and six unfamiliar-actor intensity pairs. Keep director preferences, engineering controls and the independent voice votes separate. The human intensity pairs are an easy check for a large change. Compare every future set with simple audio measurements before spending money on model calls.

Run from the repository root. The first two reports read the checked-in results. The performance report also needs the local rating snapshot. The final command retrieves pinned public assets on cache miss and computes an independent loudness baseline with FFmpeg.

```sh
PYTHONPATH=src .venv/bin/python benchmarks/scripts/report_director_listening.py regression
PYTHONPATH=src .venv/bin/python benchmarks/scripts/report_director_listening.py transfer
PYTHONPATH=src .venv/bin/python benchmarks/scripts/report_director_listening.py performance
PYTHONPATH=src .venv/bin/python benchmarks/scripts/heldout_delivery.py
```

For full receipt verification, use `director_listening.py` with each stage name and no flags on the original machine. It checks request hashes, response IDs, usage, labels and panel bindings against the retained receipts. Keep new comparisons under a separate attempt. Before tuning again, freeze fresh lines across actors and scenes. Include equally loud performances with different restraint, louder but calmer readings, and acceptable takes with varied pacing. Get blinded human decisions after any audio processing. Report false accepts, false rejects and abstentions separately. For ambiguous taste, compare with the director and record disagreement among listeners.

## Blind direction room

[Attempt 075](attempts/075-blind-direction.md) adds new dialogue and tests whether voice identity, rhythm and emotional intensity survive changes in delivery. The room uses a separate directory and autosaves on loopback. Use **Save & next** through the last pair, then **Summary** to reveal the listeners or export a backup. Revealing a pair early is optional. Keep blind ratings and any corrections separate.

Rebuild the numbered WAVs from retained stock generations and the pinned CREMA-D sources, then open the room on a free port. The first command downloads public source files if needed and requires FFmpeg. The remaining commands use local data. No paid model calls.

```sh
PYTHONPATH=src .venv/bin/python benchmarks/scripts/direction_panel.py
PYTHONPATH=src .venv/bin/python benchmarks/scripts/build_direction_room.py
PYTHONPATH=src .venv/bin/python benchmarks/scripts/audition_session.py --home output/evals/director-audition075 --port 8801
```

Run the following separately to score the saved results. The first command omits personal ratings. The second includes the latest local judgments and the third distinguishes original blind calls from corrections. Prior rooms keep their own ratings.

```sh
PYTHONPATH=src .venv/bin/python benchmarks/scripts/report_direction.py
PYTHONPATH=src .venv/bin/python benchmarks/scripts/report_direction.py --director
PYTHONPATH=src .venv/bin/python benchmarks/scripts/audition_report.py --home output/evals/director-audition075
```

On the original machine, replay the receipts using `PYTHONPATH=src .venv/bin/python benchmarks/scripts/listen_direction.py` after materializing the WAVs. Use a new attempt for subsequent runs. Once reviewed, these examples are development material. Keep a separate blind set for independent confirmation.

## Five complementary audio evaluations

[Attempt 076](attempts/076-iteration.md) splits five questions that previously shared a verdict. Use the same input hashes, case order and label definitions for future comparisons. Keep the speech generator, critic, selector and reviewer identities separate. An improvement in a subtest does not prove that the director prefers the finished work.

| Question | Reference | What to measure |
| --- | --- | --- |
| Was the signal edited correctly? | Known transforms and intact controls | Measured effect, false passes and false failures |
| Does it sound like the same person? | Blind continuity calls, with actor IDs as a separate diagnostic | Audible mismatch versus mistaken rejection |
| Did the listener hear the requested change? | Blind decisions on timing and emotion | Unnoticed, excessive and lost changes |
| Is the acting convincing? | Personal preference on single reads, then direct acting comparisons | High preference agreement and comparative wins |
| Does autonomous iteration help? | Blind first-versus-selected overall choice | Wins, losses, ties, neither, unchanged, total spend |

To reproduce measurements from this checkout, use the project virtual environment. Recreate public inputs with `direction_panel.py` if the temporary WAVs are missing. The calibration reports require the local 075 rating snapshot. No private notes or labels go into a provider prompt.

```sh
export PYTHONPATH=src
.venv/bin/python benchmarks/scripts/technical076.py
.venv/bin/python benchmarks/scripts/calibration076.py score all
.venv/bin/python benchmarks/scripts/report_iteration076.py
.venv/bin/python benchmarks/scripts/iteration_room.py build
.venv/bin/python benchmarks/scripts/iteration_room.py serve
```

Once the eight pairs are rated, use `iteration_room.py score` to see separate blind and corrected results. The server key stays local. Back up the entire `output/evals/director-audition076` directory privately to preserve the pairing. A blind export by itself deliberately omits the answer key. To replay original provider receipts without submitting requests, use `iteration076.py` without flags and `calibration076.py replay all` in the source checkout.

A future run should use a new attempt and separate receipt directory. Keep this panel frozen as development evidence. For stronger causal claims, add equal-budget random retries without feedback, hold the same actor and starting take fixed, counterbalance presentation and collect independent ratings before tuning. Compare false accept counts first, then lost usable takes and extra attempts. Report the human denominators even when the system retained its first take.

## Independent ratings before choosing a favourite

[Attempt 077](attempts/077-independent-acceptability.md) is the standing director calibration protocol. Retain artistic quality, acceptability, willingness to keep trying, and relative preference independently. Never infer that a change in willingness to retry proves a change in perceived quality. Compare exact repeat presentations separately and keep unresolved judgment differences visible.
