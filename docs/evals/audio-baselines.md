# Story 199 audio baselines · 2 January 2027

The [frozen snapshot](story-199-audio-freeze.json) preserves 121 score rows across 19 registry entries and SHA-256 digests for 716 files. [The registry](registry.yaml) tracks subsequent runs. The freeze includes diagnostic failures and superseded cases so future comparisons can explain why the protocol changed.

**Use these pilots for assisted review.** Keep words, technical integrity and plausible acting separate. Preserve credible alternatives and uncertainty for the director. No pilot qualifies a listener to approve or discard performances autonomously.

| Question | Evidence | Limit |
|---|---|---|
| Can a listener catch a bad retake? | [072 controls](attempts/072-native-listening.md), [073 outliers](attempts/073-audition-calibration.md), [074 transfer](attempts/074-director-listening.md), [075 blind direction](attempts/075-blind-direction.md) | Retain known edits, missed faults, false alarms and abstentions. A simple loudness check also solved the six transfer examples. |
| Should we try again or keep a take? | [076 iteration](attempts/076-iteration.md), [077 individual ratings](attempts/077-independent-acceptability.md), [078 recognition](attempts/078-recognition.md) | Keep individual acceptability separate from preference. A director may keep several takes or reject them all. |
| Does the character persist? | [079 continuity](attempts/079-continuity.md), [080 crossover](attempts/080-crossover.md) | Eleven v4 cleared both roles in the 15-engine pilot. Verify each new cast across scenes. Perceived identity and personality can diverge. |
| Can actors vary delivery? | [081 emotion](attempts/081-emotion.md), [082 paired](attempts/082-paired.md), [083 placement](attempts/083-placement.md), [084 separated tasks](attempts/084-separated.md), [085 alternate briefs](attempts/085-misses.md) | Use 084–085 for separate range, scene fit and identity checks. The director stopped 083 because the text suggested sarcasm. |
| Is the intended listener audible? | [086 superseded](attempts/086-audience.md), [087 screened words](attempts/087-audience.md), [088 prompts](attempts/088-audience-prompts.md), [089 contexts](attempts/089-contexts.md) | Keep forced guesses and probabilities. Wording compromised 086. A different listener guess can still fit the direction. |
| Where does the director draw the line? | [090 plausibility](attempts/090-plausibility.md#director-calibration--2027-01-02) | Neon agreed on 5/7 and accepted 1/4 director rejections. Astra agreed on 4/7 and accepted 3/4. Two uncertain answers remain separate. Six of nine cases were selected for disagreements. |

## Verify and replay

Run from the checkout root with the project virtual environment. This checks the preserved evidence and replays the later scores offline. Use the introducing commit when reproducing historical scorer behavior. Individual attempts describe any extra local receipt or public dataset requirements.

```sh
set -e
export PYTHONPATH=src
.venv/bin/python - <<'PY'
import hashlib, json
from pathlib import Path
snapshot = json.loads(Path("docs/evals/story-199-audio-freeze.json").read_text())
files = snapshot["files"]
for name, expected in files.items():
    if hashlib.sha256(Path(name).read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Changed evidence: {name}")
print(f"Verified {len(files)} evidence files")
PY
for task in 084 085 088 089 090; do
  .venv/bin/python "benchmarks/scripts/score${task}.py"
done
.venv/bin/python benchmarks/scripts/score086.py --round 087
```

The snapshot covers 586 WAVs, 37 fixture JSON files, 74 result JSON files and 19 attempt records. Keep raw provider receipts, private notes and randomized session order local. Earlier CREMA-D controls use the pinned sources and verification instructions in the [listening protocol](audio-understanding.md).

## Compare the next model

For a new judge, keep the WAV hashes and blind director labels fixed. For a new generator, keep scripts, briefs and listener settings fixed and collect fresh blind ratings. Preserve the original run and assign a new identity. Record delivery, technical faults, missed rejections and unnecessary retries separately. Confirm promising results on unseen scenes without selecting for disagreements. See [voice performance design](voice-performance.md) before changing any test.
