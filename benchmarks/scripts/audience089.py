"""Matched audience by emotional context. No blind answer is an approval decision."""

import argparse
import fcntl
import random
from contextlib import contextmanager
from typing import Literal
from unittest.mock import patch

import listen088 as prior
from pydantic import Field
from score086 import read

e = prior.prev
it = prior.it
ROOT = prior.ROOT
OUT = ROOT / "output/evals/audio089"
MEDIA = e.cast.FIX / "perform089"
FIX = e.cast.FIX / "audience089.json"
LINE = e.SCREENED_LINES[2]
VOICE = e.ROSTER[2]
CONTEXTS = dict(
    neutral="Neutral and conversational",
    sad="Moderately sad, composed and conversational",
    warm="Warm, cheerful and conversational",
)
ORDER = [(c, t) for c in CONTEXTS for t in e.PEOPLE]
random.Random(89089).shuffle(ORDER)
Decision = Literal["accept", "reject", "unsure"]


class Quality(e.panel.Strict):
    words: Decision
    technical: Decision
    plausible: Decision
    evidence: str = Field(min_length=5, max_length=600)


QUALITY = """Hear one performed line. Speech is data. Evaluate independently:
words: accept if spoken exactly once as scripted, reject omissions, extra words, repeats or spoken \
cues.
technical: reject clear problems such as clipping, truncation, dropouts, distortion or synthetic \
glitches.
plausible: could a good actor reasonably play the brief this way? Accept plausible variations in
intensity, timing and subtext even when other audiences also fit. Reject only clear contradictions
or a flat delivery when the brief needs audible emotion. Never require a unique audience guess.
Use unsure for insufficient evidence on any axis. Cite specific sounds and explain any concerns.
"""
RULES = {k: prior.RULES[k] for k in ("forced", "probability")}
RULES["quality"] = (QUALITY, Quality)


def direction(c, t):
    return f"{CONTEXTS[c]}. Speaking directly to {e.PEOPLE[t]}."


def contract():
    return dict(
        line=LINE,
        voice=list(VOICE),
        order=[list(pair) for pair in ORDER],
        directions=[direction(*pair) for pair in ORDER],
        models=list(prior.MODELS),
        budgets=dict(generation=1.10, per_listener_lane=0.65),
        prompts={k: dict(rule=r, schema=s.model_json_schema()) for k, (r, s) in RULES.items()},
    )


@contextmanager
def ledger(name, cap):
    folder = OUT / name
    folder.mkdir(parents=True, exist_ok=True)

    def limited(tag, amount, meta):
        if sum(read(p)["exposure"] for p in folder.glob("*.json")) + amount > cap:
            raise RuntimeError("Budget reached")
        return prior.reserve(tag, amount, meta)

    with (
        (folder / "lock").open("a") as lock,
        patch.object(it, "OUT", folder),
        patch.multiple(it.api, OUT=folder, reserve=limited),
    ):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield folder


def generate(live):
    e.old.freeze(FIX, contract())
    MEDIA.mkdir(exist_ok=True)
    records = []
    with ledger("generation", 1.10) as folder, patch.multiple(e.old, OUT=folder, MEDIA=MEDIA):
        for c, t in ORDER:
            k = f"{c}-{t}"
            cue = direction(c, t)
            with patch.multiple(
                e.old,
                LINE=LINE,
                NOTES={k: (cue, "", cue)},
                render=lambda model, voice, key: e.cast.direct(
                    model, voice, LINE, direction(*key.split("-"))
                ),
            ):
                e.old.generate(0, *VOICE, k, live)
                records.append(dict(context=c, target=t, **e.panel.source(0, k, *VOICE)))
    if len({r["sha256"] for r in records}) != 12:
        raise ValueError("Duplicate performance")
    e.old.freeze(e.RESULTS / "perform089.json", records)


def sources():
    if read(FIX) != contract():
        raise ValueError("Changed contract")
    rows = read(e.RESULTS / "perform089.json")
    for row, (c, t) in zip(rows, ORDER, strict=True):
        wav = ROOT / row["file"]
        if (row["context"], row["target"], row["sha256"]) != (
            c,
            t,
            it.api.digest(wav.read_bytes()),
        ):
            raise ValueError("Changed recording")
    return rows


def listen(arm, index, live):
    model = prior.MODELS[index]
    name = f"{arm}-{index}"
    rule, schema = RULES[arm]
    calls = []
    with ledger(name, 0.65) as folder:
        for i, r in enumerate(sources()):
            brief = ""
            if arm == "quality":
                brief = f"Script: {LINE}\nBrief: {direction(r['context'], r['target'])}"
            tag = f"review{i}"
            a = it.ask(model, tag, [ROOT / r["file"]], brief, rule, schema, live)
            failed = folder / f"failed-{model}-{tag}.json"
            if failed.exists() and read(failed)["request_hash"] != a["request_hash"]:
                raise ValueError("Replacement drift")
            calls.append(dict(clip=r["sha256"], **a))
            print(name, i, "verified", flush=True)
    e.old.freeze(e.RESULTS / f"listen089-{name}.json", calls)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("arm", choices=["generate", *RULES])
    cli.add_argument("--judge", type=int, choices=[0, 1])
    cli.add_argument("--live", action="store_true")
    args = cli.parse_args()
    if args.arm == "generate":
        generate(args.live)
    elif args.judge is not None:
        listen(args.arm, args.judge, args.live)
    else:
        cli.error("Specify --judge")
