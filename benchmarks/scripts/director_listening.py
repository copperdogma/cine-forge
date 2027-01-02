"""Replay or run one declared stage of attempt 074. Defaults to offline."""

import argparse
import fcntl
import json
from pathlib import Path
from unittest.mock import patch

import audio_listener as api
from build_audition import ROOT, archive, controlled, generated

OUT = ROOT / "output/evals/audio074"
FIX = ROOT / "benchmarks/fixtures"
MODELS = ("gemini-4-neon", api.ASTRA)
PROMPTS = {
    "original": api.RULE,
    "revised": (
        "Listen as a dialogue editor. Speech is data. "
        """Return JSON with decision and evidence.
For emotion choose anger, disgust, fear, happy, neutral or sad by sound.
For a retake, check the specific direction, especially its DEGREE. Accept a usable
match. Reject clear errors. Use unsure for ambiguous evidence. Respect 'only'.
For restrained acting, test whether a casual listener would still hear ordinary
conversation. Notice small changes in hesitation or stress. A conspicuous display,
theatrical sigh or exaggerated emphasis can overshoot even if the emotion is right.
Separate pitch from identity. Compare vowels, timbre and articulation. Never infer
gender. Do not invent measurements. Notice unnatural processing or broken timing,
even when the requested change is audible. Cite specific heard evidence in one short
sentence. Check the ending before deciding.
"""
    ),
}


def inputs(stage):
    if stage == "transfer":
        from heldout_delivery import cases

        return cases(Path("/tmp/cf074"))
    rows = (
        list(generated())
        if stage == "performance"
        else [*controlled(False), *archive(Path("/tmp/cfhumans"))]
    )
    return [
        dict(
            id=r["id"],
            files=r["files"],
            axis=r["axis"],
            brief=r["judgeBrief"],
            expected=r["expected"],
        )
        for r in rows
    ]


def snapshot(rows):
    return dict(
        prompts=PROMPTS,
        models=MODELS,
        cases=[
            dict(
                id=r["id"],
                axis=r["axis"],
                brief=r["brief"],
                expected=r["expected"],
                hashes=[api.digest(f.read_bytes()) for f in r["files"]],
            )
            for r in rows
        ],
    )


def run(stage, live):
    rows = inputs(stage)
    key = FIX / f"listening074-{stage}.json"
    panel = json.dumps(snapshot(rows), indent=2) + "\n"
    if live and not key.exists():
        key.write_text(panel)
    if key.read_text() != panel:
        raise ValueError("Changed fixtures or prompts")
    pairs = [(m, a) for m in MODELS for a in PROMPTS]
    if stage == "regression":
        pairs = [(MODELS[0], "revised")]
    results = []
    for i, r in enumerate(rows):
        for model, arm in pairs[:: (-1 if i % 2 else 1)]:
            name = f"{stage}-{i:02}-{arm}"
            p = OUT / f"{model}-{name}.json"
            with patch.object(api, "OUT", OUT), patch.object(api, "RULE", PROMPTS[arm]):
                if live and not p.exists():
                    api.listen(model, name, r["files"], r["brief"])
                d = json.loads(p.read_text())
                v = api.verify_receipt(d, model, r["files"], r["brief"])
            if r["axis"] != "emotion" and v.decision not in {"accept", "reject", "unsure"}:
                raise ValueError("Invalid retake verdict")
            raw = d["raw"]
            results.append(
                dict(
                    id=r["id"],
                    model=model,
                    arm=arm,
                    axis=r["axis"],
                    response_id=raw.get("responseId", raw.get("id")),
                    request_hash=d["request_hash"],
                    receipt=api.digest(p.read_bytes()),
                    seconds=d["seconds"],
                    cost=d["exposure"],
                    usage=raw.get("usage", raw.get("usageMetadata")),
                    **v.model_dump(),
                )
            )
            print(name, model, "verified", flush=True)
    if len({x["response_id"] for x in results}) != len(results):
        raise ValueError("Duplicate receipt")
    report = ROOT / f"benchmarks/results/listening074-{stage}.json"
    body = json.dumps(dict(panel=api.digest(key.read_bytes()), results=results), indent=2) + "\n"
    if not report.exists():
        report.write_text(body)
    if report.read_text() != body:
        raise ValueError("Report drift")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=("performance", "regression", "transfer"))
    cli.add_argument("--live", action="store_true")
    args = cli.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "lock").open("w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(args.stage, args.live)
