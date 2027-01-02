"""Freeze, run or report the audio-understanding pilot. No paid calls by default."""

import argparse
import fcntl
import json
import wave
from pathlib import Path

from audio_cases import cases
from audio_listener import OUT, RATES, digest, listen, verify_receipt

KEY = Path(__file__).resolve().parents[1] / "fixtures/audio_understanding.json"


def verified(root):
    rows = cases(root)
    for row, key in zip(rows, json.loads(KEY.read_text())["cases"], strict=True):
        if any(row[k] != key[k] for k in ("id", "axis", "brief", "expected")) or [
            digest(f.read_bytes()) for f in row["files"]
        ] != [v["sha256"] for v in key["inputs"]]:
            raise ValueError("Golden drift: " + row["id"])
    return rows


def score(rows, answers):
    emotion = controls = unsafe = missed = unsure = 0
    for row in rows:
        pred = answers.get(row["id"])
        gold = row["expected"]
        if row["axis"] == "emotion":
            emotion += pred == gold
        else:
            controls += pred == gold
            unsafe += pred == "accept" and gold == "reject"
            missed += pred == "reject" and gold == "accept"
        unsure += pred == "unsure"
    complete = len(rows) == len(answers) == 16 and set(answers) == {row["id"] for row in rows}
    return dict(
        emotion=emotion,
        controls=controls,
        false_accepts=unsafe,
        false_rejects=missed,
        unsure=unsure,
        complete=complete,
        numeric_gate=complete and emotion >= 5 and controls >= 8 and unsafe == 0,
    )


def run(rows, model, paid):
    answers = {}
    probe = OUT / "probe.wav"
    items = [
        dict(
            id=n,
            files=[probe],
            brief="Does this take contain clearly spoken dialogue? Accept if so, otherwise reject.",
        )
        for n in ("native", "parity")
    ]
    for row in items + rows:
        name = row["id"]
        path = OUT / f"{model}-{name}.json"
        if not path.exists() and paid:
            listen(model, name, row["files"], row["brief"])
        if not path.exists():
            break
        data = json.loads(path.read_text())
        if (
            data["inputs"] != [digest(p.read_bytes()) for p in row["files"]]
            or data["brief"] != row["brief"]
            or data["model"] != model
        ):
            raise ValueError("Attempt mismatch")
        if "verdict" not in data:
            print(model, "incomplete", name)
            break
        verdict = verify_receipt(data, model, row["files"], row["brief"])
        if name not in {"native", "parity"}:
            answers[name] = verdict.decision
            print(model, name, row["expected"], answers[name], flush=True)
    return score(rows, answers)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=Path("/tmp/cfhumans"), type=Path)
    parser.add_argument(
        "--live", action="store_true", help="Allow serial paid calls up to $5 cumulative"
    )
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    with (OUT / "lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows = verified(args.root)
        with wave.open(str(OUT / "probe.wav"), "wb") as f:
            f.setparams((1, 2, 16000, 0, "NONE", "NONE"))
            f.writeframes(bytes(32000))
        freeze = {
            f.name: digest(f.read_bytes()) for f in [KEY, *Path(__file__).parent.glob("audio_*.py")]
        }
        target = OUT / "pilot.freeze"
        if args.live and not target.exists():
            target.write_text(json.dumps(freeze))
        if args.live and freeze != json.loads(target.read_text()):
            raise ValueError("Changed harness")
        failures = []
        for model in RATES:
            try:
                print(model, run(rows, model, args.live), flush=True)
            except Exception as exc:
                failures.append(model)
                print(model, type(exc).__name__, str(exc)[:150], flush=True)

        if failures:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
