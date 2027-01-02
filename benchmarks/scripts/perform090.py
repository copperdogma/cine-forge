"""Paired, brief-aware listening with hidden acting instructions."""

import argparse
import random
from unittest.mock import patch

import audience089 as a
from scenes090 import TIERS, scene

e = a.e
OUT = a.ROOT / "output/evals/audio090"
MEDIA = e.cast.FIX / "perform090"
FIX = e.cast.FIX / "perform090.json"
CAP = 0.55
ORDER = [scene(i, t) for i in range(9) for t in TIERS]
random.Random(90090).shuffle(ORDER)


def contract():
    return dict(
        order=ORDER,
        model=e.cast.GOOGLE,
        judges=list(a.prior.MODELS),
        rule=a.QUALITY,
        schema=a.Quality.model_json_schema(),
        cap_per_lane=CAP,
    )


def generate(index, live):
    MEDIA.mkdir(exist_ok=True)
    records = []
    with (
        patch.object(a, "OUT", OUT),
        a.ledger(f"generate-{index}", CAP) as folder,
        patch.multiple(e.old, OUT=folder, MEDIA=MEDIA),
    ):
        for job in ORDER[index::3]:
            i = job["scene"]
            k = job["tier"]
            line, cue = job["line"], job["cue"]

            def render(model, voice, key, text=line, note=cue):
                return e.cast.direct(model, voice, text, note)

            with patch.multiple(e.old, LINE=line, NOTES={k: (cue, "", cue)}, render=render):
                e.old.generate(i, e.cast.GOOGLE, job["voice"], k, live)
                records.append(dict(**job, **e.panel.source(i, k, e.cast.GOOGLE, job["voice"])))
    e.old.freeze(e.RESULTS / f"perform090-{index}.json", records)


def sources(index):
    rows = a.read(e.RESULTS / f"perform090-{index}.json")
    for job, r in zip(ORDER[index::3], rows, strict=True):
        if any(r[k] != v for k, v in job.items()) or r["sha256"] != a.it.api.digest(
            (a.ROOT / r["file"]).read_bytes()
        ):
            raise ValueError("Assignment drift")
    return rows


def listen(index, judge, live):
    name = f"listen-{index}-{judge}"
    model = a.prior.MODELS[judge]
    calls = []
    with patch.object(a, "OUT", OUT), a.ledger(name, CAP) as folder:
        for n, r in enumerate(sources(index)):
            brief = f"Script: {r['line']}\nScene: {r['context']}\nBrief: {r['direction']}"
            tag = f"review{n}"
            answer = a.it.ask(model, tag, [a.ROOT / r["file"]], brief, a.QUALITY, a.Quality, live)
            failed = folder / f"failed-{model}-{tag}.json"
            if failed.exists() and a.read(failed)["request_hash"] != answer["request_hash"]:
                raise ValueError("Replacement drift")
            calls.append(dict(clip=r["sha256"], **answer))
            print(name, n, "verified", flush=True)
    e.old.freeze(e.RESULTS / f"listen090-{index}-{judge}.json", calls)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("lane", type=int, choices=range(3))
    cli.add_argument("--judge", type=int, choices=(0, 1))
    cli.add_argument("--live", action="store_true")
    args = cli.parse_args()
    if a.read(FIX) != contract():
        raise ValueError("Contract drift")
    if args.judge is None:
        generate(args.lane, args.live)
    else:
        listen(args.lane, args.judge, args.live)
