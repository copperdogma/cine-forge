"""Prompt comparison on 077 and paired fresh evaluation, with one shared spend cap."""

import argparse
import fcntl
import json
from collections import Counter
from unittest.mock import patch

import iteration076 as it
import solo_eval as solo

OUT = it.ROOT / "output/evals/audio078"
RESULTS = it.ROOT / "benchmarks/results"
RULES = {
    "original": it.CRITIC,
    "cues": it.CRITIC
    + """
Before deciding, identify the essential emotional beats and constraints. Listen for
each in the actual delivery. Describe where in the words you hear it, using changes
in pace, breath, emphasis, pitch or tone. For a transition compare the start and end.
For mixed feelings, listen for both layers. A line can be fluent and well acted
yet miss the brief. Reject if any essential cue is absent, flat or contradicted.
A subtle cue counts if perceptible. Never infer a feeling from the text alone.
Check the verdict against your evidence. Direct the most important missing beat.
""",
    "contrast": it.CRITIC
    + """
Imagine hearing this without the direction. What would you actually hear the speaker
feeling? Compare that reading with the closest plausible miss, such as ordinary
conversation, a single sustained emotion or a different intensity. What specific
moment in the voice distinguishes the requested reading from that alternative?
If the ordinary reading explains everything and the target is missing, reject.
If genuinely torn, use unsure. Accept understated acting when the distinction is
audible. Do not require a particular technique. State the contrast briefly and
give a playable note that preserves the intended scale.
""",
}


def freeze(path, data):
    body = json.dumps(data, indent=2) + "\n"
    if not path.exists():
        with path.open("x") as f:
            f.write(body)
    if path.read_text() != body:
        raise ValueError(f"Drift in {path}")


def review(row, j, arm, live, media, prefix):
    wav = media / f"{row['id']}-{j}.wav"
    if it.api.digest(wav.read_bytes()) != row["hashes"][j]:
        raise ValueError("Wrong audio")
    prompt = f"Line: {row['line']}\nDirection: {row['brief']}"
    return it.ask(
        it.api.ASTRA,
        f"{prefix}-{arm}-{row['id']}-{j}",
        [wav],
        prompt,
        RULES[arm],
        it.Critique,
        live,
    )


def calibration(live):
    key, rows, _ = solo.materialize(solo.HOME)
    s = solo.Session.model_validate_json((solo.HOME / "rating-00000149.json").read_bytes())
    assert solo.score(s, key, rows)["recognized"] == 18
    first = {}
    for i, arm in key["order"]["solo"].items():
        first.setdefault((arm["scene"], arm["take"]), s.ratings[i].action != "reject")
    freeze(it.FIX / "recognition078.json", RULES)
    results = {}
    for arm in RULES:
        reviews = {}
        counts = Counter(matches=0, false_accepts=0, false_rejects=0, unsure=0)
        for k, row in rows.items():
            reviews[k] = []
            for j in range(3):
                r = (
                    row["reviews"][j]
                    if arm == "original"
                    else review(row, j, arm, live, solo.FIX, "dev")
                )
                reviews[k].append(r)
                d = r["decision"]
                counts[
                    "unsure"
                    if d == "unsure"
                    else "matches"
                    if (d == "accept") == first[k, j]
                    else "false_rejects"
                    if first[k, j]
                    else "false_accepts"
                ] += 1
            print(arm, k, flush=True)
        flat = sum(reviews.values(), [])
        assert len({r["response_id"] for r in flat}) == 24
        results[arm] = dict(
            counts=dict(counts),
            reviews=reviews,
            cost=sum(r["cost"] for r in flat),
            latency_ms=sum(r["seconds"] for r in flat) * 1000 / 24,
        )
        print(arm, counts, flush=True)

    def rank(a):
        c = results[a]["counts"]
        return (
            c["matches"] < 18 or c["false_rejects"] > 3,
            c["false_accepts"],
            -c["matches"],
            c["unsure"],
        )

    best = min(results, key=rank)
    challenger = min(["cues", "contrast"], key=rank) if best == "original" else best
    freeze(RESULTS / "recognition078.json", dict(best=best, challenger=challenger, arms=results))


LINES = [
    (
        "Oh, you kept the ticket.",
        "You recognize a souvenir from your first date. Start surprised, then let "
        "affectionate amusement arrive on the final word.",
    ),
    (
        "Leave the keys on the counter.",
        "Your ex is moving out. Keep it practical, but let a little hurt break "
        "through near the end. No tears.",
    ),
    (
        "Nobody else has seen this, right?",
        "You have just discovered a small embarrassing typo. Start breezy and become "
        "mildly anxious. No panic.",
    ),
    (
        "I can hear the river now.",
        "You are guiding a lost friend in the dark. Move from cautious listening to "
        "genuine relief, keeping your voice low.",
    ),
    (
        "That's the third one this morning.",
        "A colleague has broken another mug. Dry, weary irritation throughout. Speak "
        "directly to them without raising your voice.",
    ),
    (
        "Don't wake him up.",
        "You're smiling at a puppy asleep on your lap. A fond, playful whisper to "
        "someone sitting beside you.",
    ),
    (
        "You said it would be empty.",
        "You hear footsteps in a house you thought was abandoned. Hushed alarm with "
        "an edge of accusation toward your companion.",
    ),
    (
        "We actually made it.",
        "You've just crossed the finish line together. Breathless disbelief opens "
        "into delighted laughter in the words, with no extra sounds.",
    ),
]
MEDIA = it.FIX / "iteration078"
REPORT = RESULTS / "iteration078.json"


def fresh(live):
    calibration(False)
    arm = json.loads((RESULTS / "recognition078.json").read_text())["challenger"]
    MEDIA.mkdir(exist_ok=True)
    freeze(
        it.FIX / "iteration078.json",
        dict(
            critic=RULES[arm],
            choose=it.CHOOSE,
            cases=[dict(line=line, brief=b) for line, b in LINES],
        ),
    )
    with patch.multiple(it, MEDIA=MEDIA, RESULT=REPORT, CRITIC=RULES[arm]):
        rows = [it.run_case(i, *line, live) for i, line in enumerate(LINES)]
    for row in rows:
        row["baseline"] = [review(row, j, "original", live, MEDIA, "test") for j in range(3)]
        print("paired", row["id"], flush=True)
    receipts = [r for row in rows for r in [*row["reviews"], *row["baseline"], row["pick"]]]
    if len({r["response_id"] for r in receipts if r["response_id"]}) != 56:
        raise ValueError("Duplicate or missing response ID")
    freeze(
        REPORT,
        dict(arm=arm, panel=it.api.digest((it.FIX / "iteration078.json").read_bytes()), cases=rows),
    )
    freeze(
        it.FIX / "solo078.json",
        dict(
            report=it.api.digest(REPORT.read_bytes()),
            cases=[dict(id=r["id"], hashes=r["hashes"]) for r in rows],
        ),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["calibrate", "fresh"])
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    with (
        (OUT / "lock").open("w") as lock,
        patch.object(it.api, "OUT", OUT),
        patch.object(it, "OUT", OUT),
    ):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.stage == "calibrate":
            calibration(args.live)
        else:
            fresh(args.live)


if __name__ == "__main__":
    main()
