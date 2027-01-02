"""Run independent, budgeted prompts over the frozen nine-card 087 audition."""

import argparse
import fcntl
import json
from typing import Literal
from unittest.mock import patch

import audience086 as prev
import score086
from pydantic import Field

it = prev.panel.it
ROOT = prev.cast.ROOT
OUT = ROOT / "output/evals/audio088"
FIX = prev.cast.FIX / "listen088.json"
MODELS = prev.panel.listener.JUDGES
LABELS = tuple(prev.PEOPLE)
CAP = 1.65
reserve = it.api.reserve


class Forced(prev.panel.Strict):
    choice: Literal["child", "friend", "employee", "parent"]
    evidence: str = Field(min_length=5, max_length=550)


Percent = Field(ge=0, le=100, strict=True)


class Distribution(prev.panel.Strict):
    child: int = Percent
    friend: int = Percent
    employee: int = Percent
    parent: int = Percent
    evidence: str = Field(min_length=5, max_length=550)


RULES = {
    "original": (prev.RULE, prev.Heard),
    "forced": (
        prev.RULE.replace(
            "or unsure if the relationship is unclear.",
            "and pick exactly one most likely listener even if uncertain.",
        ),
        Forced,
    ),
    "probability": (
        prev.RULE.replace("Choose child", "Consider child").replace(
            "or unsure if the relationship is unclear.",
            "and assign probabilities across these four listeners. "
            "Use integer percentages totaling 100. "
            "Reflect uncertainty in the spread. Give the most likely listener the largest share.",
        ),
        Distribution,
    ),
}


def inputs():
    read = score086.read
    path = prev.RESULTS / "listen087.json"
    rows = read(path)
    fixture = read(prev.cast.FIX / "perform087.json")
    score086.verify(rows, read(prev.RESULTS / "perform087.json"), fixture, ROOT)
    clean = prev.clean_performances(rows)
    human = read(prev.RESULTS / "perform087-director.json")
    if (human["phase"], human["revision"], human["source_sha256"]) != (
        "blind",
        17,
        it.api.digest(path.read_bytes()),
    ) or set(human["cases"]) != {r["id"] for r in clean}:
        raise ValueError("Wrong director evidence")
    if (
        len(clean) != 9
        or fixture["rule"] != prev.RULE
        or fixture["judges"] != list(MODELS)
        or fixture["schema"] != prev.Heard.model_json_schema()
    ):
        raise ValueError("087 drift")
    return clean, human["cases"]


def contract(rows):
    return dict(
        models=list(MODELS),
        cap_per_arm=CAP,
        clips=[r["id"] for r in rows],
        prompts={k: dict(rule=v[0], schema=v[1].model_json_schema()) for k, v in RULES.items()},
        director_digest=it.api.digest((prev.RESULTS / "perform087-director.json").read_bytes()),
    )


def bounded(name, amount, meta):
    spent = sum(json.loads(p.read_text())["exposure"] for p in it.OUT.glob("*.json"))
    if spent + amount > CAP:
        raise RuntimeError("Arm budget reached")
    return reserve(name, amount, meta)


def run(arm, live):
    rows, _ = inputs()
    prev.old.freeze(FIX, contract(rows))
    directory = OUT / arm
    directory.mkdir(parents=True, exist_ok=True)
    rule, schema = RULES[arm]
    calls = []
    with (
        (directory / "lock").open("a") as lock,
        patch.object(it, "OUT", directory),
        patch.multiple(it.api, OUT=directory, reserve=bounded),
    ):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for n, row in enumerate(rows):
            for model in MODELS:
                tag = f"review{n}"
                answer = it.ask(model, tag, [ROOT / row["path"]], "", rule, schema, live)
                failed = directory / f"failed-{model}-{tag}.json"
                if (
                    failed.exists()
                    and json.loads(failed.read_text())["request_hash"] != answer["request_hash"]
                ):
                    raise ValueError("Replacement drift")
                calls.append(dict(clip=row["id"], **answer))
                print(arm, n, model, "verified", flush=True)
    prev.old.freeze(prev.RESULTS / f"listen088-{arm}.json", calls)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("arm", choices=RULES)
    cli.add_argument("--live", action="store_true")
    args = cli.parse_args()
    run(args.arm, args.live)
