"""Same recordings, paired judgments, common blind pass and counterbalanced cue order."""

import argparse
import fcntl
import random
from typing import Literal
from unittest.mock import patch

import emotion082 as e
import listen081 as p


class Heard(p.Heard):
    tone: Literal[*e.LABELS]


class Blind(p.Strict):
    A: Heard
    B: Heard
    C: Heard


BLIND = p.BLIND.replace("of the same sentence", "of different lines")
REVISED = (
    p.GUIDED
    + """Before scoring met, test the strongest competing reading. Does the breath sound
like relief or terror? Is praise sincere or mocking? Is a polite voice simply friendly?
Find a specific audible change that distinguishes the requested reading from the alternative.
A gasp, pause or pleasant voice alone proves neither. Track what happens through the last word.
Reject a missing beat or a stronger competing reading. If tied, use unsure. Briefly name
the alternative and the deciding sound. Keep acting quality and identity independent.
"""
)


def schedule():
    rng = random.Random(82082)
    jobs = []
    for i in range(len(e.ROSTER)):
        arms = ["short", "rich"]
        mask = rng.randrange(1, 7)
        for j in range(2):
            keys = [arms[((mask >> n) & 1) ^ j] + "-" + k for n, k in enumerate(e.TONES)]
            rng.shuffle(keys)
            jobs.append((i, j, keys))
    rng.shuffle(jobs)
    return jobs


def brief(i, keys, blind):
    lines = []
    for letter, k in zip(p.KEYS, keys, strict=True):
        text = " ".join(e.script(i, k))
        if not blind:
            text += " " + " ".join(e.config(k)[:2])
        lines.append(f"{letter}: {text}")
    if blind:
        lines.extend(f"{k} = {v}" for k, v in e.LABELS.items())
    return "\n".join(lines)


def source(i, key):
    with patch.multiple(e.old, LINE=" ".join(e.script(i, key)), NOTES={key: e.config(key)}):
        return p.source(i, key, *e.ROSTER[i])


def collect(inputs, live):
    calls = []
    heard = {}
    for idx, (i, j, keys) in enumerate(schedule()):
        phases = ["baseline", "revised"]
        if idx % 2:
            phases.reverse()
        for phase in ["blind", *phases]:
            paths = [p.wavefile(i, k) for k in keys]
            blind = phase == "blind"
            if not blind:
                paths.insert(0, p.wavefile(i, "neutral"))
            rule = {"blind": BLIND, "baseline": p.GUIDED, "revised": REVISED}[phase]
            schema = Blind if blind else p.Guided
            tag = f"panel{i}-{j}-{phase}"
            for m in p.listener.JUDGES:
                response = p.it.ask(m, tag, paths, brief(i, keys, blind), rule, schema, live)
                calls.append(dict(phase=phase, tag=tag, order=keys, **response))
                for letter, key in zip(p.KEYS, keys, strict=True):
                    if (i, key) not in inputs or (i, key, m, phase) in heard:
                        raise ValueError("Unexpected review assignment")
                    heard[i, key, m, phase] = response[letter]
            print(tag, "verified", flush=True)
    return calls, heard


def run(live):
    e.old.freeze(
        e.cast.FIX / "listen082.json",
        dict(
            blind=BLIND,
            baseline=p.GUIDED,
            revised=REVISED,
            schedule=schedule(),
            judges=p.listener.JUDGES,
            first=Blind.model_json_schema(),
            second=p.Guided.model_json_schema(),
        ),
    )
    inputs = {(i, key): source(i, key) for i in range(len(e.ROSTER)) for key in e.KEYS}
    if len({x["sha256"] for x in inputs.values()}) != len(inputs):
        raise ValueError("Duplicate recording")
    calls, heard = collect(inputs, live)
    cases = []
    references = []
    for i, (model, voice) in enumerate(e.ROSTER):
        ref = inputs[i, "neutral"]
        references.append(dict(model=model, voice=voice, **ref))
        for key in e.KEYS[:-1]:
            arm, tone = key.split("-")
            votes = {
                phase: [
                    dict(model=m, **heard[i, key, m, "blind"], **heard[i, key, m, phase])
                    for m in p.listener.JUDGES
                ]
                for phase in ["baseline", "revised"]
            }
            cases.append(
                dict(
                    id=e.old.stem(i, key),
                    model=model,
                    voice=voice,
                    arm=arm,
                    line=" ".join(e.script(i, key)),
                    tone=tone,
                    group="nuanced" if tone == "irritated" else "broad",
                    context=e.NOTES[tone][0],
                    direction=e.NOTES[tone][1],
                    reference=ref["file"],
                    reference_sha256=ref["sha256"],
                    baseline_reviews=votes["baseline"],
                    reviews=votes["revised"],
                    **inputs[i, key],
                )
            )
    e.old.freeze(e.REPORT, dict(labels=e.LABELS, cases=cases, references=references, calls=calls))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    with (
        (e.OUT / "lock").open("w") as lock,
        e.coordinates(),
        patch.object(p.it, "OUT", e.OUT),
        patch.multiple(p.it.api, OUT=e.OUT, FOUR_CLIP_SCENE=True, THREE_TAKE_PANEL=True),
    ):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run(args.live)
