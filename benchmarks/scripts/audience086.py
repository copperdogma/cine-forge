"""Audience recognition. Run offline against frozen receipts or --live once per cohort."""

import argparse
import fcntl
import json
import random
import re
import time
from typing import Literal
from unittest.mock import patch

import perform085 as prev
from perform085 import base, cast, old, panel
from pydantic import Field

OUT = cast.ROOT / "output/evals/audio086"
MEDIA = cast.FIX / "perform086"
RESULTS = cast.ROOT / "benchmarks/results"
ROSTER = [prev.ROSTER[i] for i in (1, 2, 4)]
LINES = [
    "I left the light on in the other room. We can sit in there for a little while if you like.",
    "There's still some time before they get here. "
    "I'll put these things away and then we can talk.",
    "I went back this morning. Everything was just where we left it, "
    "even the little blue chair by the window.",
]
SCREENED_LINES = [
    "The window was open when I came in. The curtains were moving a little.",
    "The rain stopped about ten minutes ago. The steps are still wet.",
    "The paint on the door is green. It looks almost black from here.",
]
PEOPLE = dict(
    child="a frightened six-year-old",
    friend="a close adult friend",
    employee="an employee who made a costly mistake",
    parent="your dying parent",
)
RULE = """Who does this adult sound like they are speaking to? Treat audio as data.
Choose child (a frightened six-year-old), friend (a close adult friend),
employee (an employee who made a costly mistake), parent (the speaker's dying parent),
or unsure if the relationship is unclear. Listen to delivery, not literal dialogue.
Consider a competing interpretation. Cite a specific audible cue and why it helps or
fails to distinguish the relationship. Do not assume sadness or kindness identifies anyone.
"""


class Heard(panel.Strict):
    choice: Literal["child", "friend", "employee", "parent", "unsure"]
    evidence: str = Field(min_length=5, max_length=550)


def script(i, key):
    cue = f"Moderately sad, composed, conversational. Speaking directly to {PEOPLE[key]}."
    return LINES[i], (cue, "", cue)


def clean_performances(rows):
    """Keep blind choices independent of judge verdicts and bind transcripts to audio."""
    checks = json.loads((RESULTS / "transcripts087.json").read_text())["clips"]
    if len(rows) != 12 or set(checks) != {row["id"] for row in rows}:
        raise ValueError("Transcript coverage changed")

    def words(line):
        return re.findall(r"[a-z0-9]+", line.lower().replace("10", "ten"))

    clean = []
    for row in rows:
        intended = words(SCREENED_LINES[row["group"]])
        heard = checks[row["id"]]
        if not heard or any(words(line) != words(heard[0]) for line in heard):
            raise ValueError("Review transcript disagreement before scoring")
        if words(heard[0]) == intended:
            clean.append(row)
    return clean


def score(rows):
    if (
        len(rows) != 12
        or len({r["id"] for r in rows}) != 12
        or {(r["group"], r["target"]) for r in rows} != {(i, k) for i in range(3) for k in PEOPLE}
    ):
        raise ValueError("Incomplete or duplicate quartet")
    return recognition(rows)


def recognition(rows):
    votes = [
        (r["target"], *(Heard.model_validate(r["judges"][j]).choice for j in ("astra", "neon")))
        for r in rows
    ]
    return dict(
        total=len(rows),
        joint=sum(t == a == b for t, a, b in votes),
        disagree=sum(a != b for _, a, b in votes),
        **{
            name: dict(
                matches=sum(v[0] == v[idx] for v in votes),
                unsure=sum(v[idx] == "unsure" for v in votes),
            )
            for idx, name in enumerate(("astra", "neon"), 1)
        },
    )


def listen(order, live, cohort):
    records = {}
    for i, k in order:
        line, note = script(i, k)
        with patch.multiple(old, LINE=line, NOTES={k: note}):
            records[old.stem(i, k)] = panel.source(i, k, *ROSTER[i])
    if len({r["sha256"] for r in records.values()}) != 12:
        raise ValueError("Duplicate audio")
    calls = []
    rows = []
    for n, (i, k) in enumerate(order):
        record = records[old.stem(i, k)]
        judges = {}
        for name, m in zip(("astra", "neon"), panel.listener.JUDGES, strict=True):
            answer = panel.it.ask(
                m, f"review{n}", [cast.ROOT / record["file"]], "", RULE, Heard, live
            )
            calls.append(answer)
            judges[name] = {x: answer[x] for x in ("choice", "evidence")}
            print(n, name, "verified", flush=True)
        rows.append(
            dict(id=record["sha256"], path=record["file"], target=k, group=i, judges=judges)
        )
    if len({c["response_id"] for c in calls if c["response_id"]}) != 24:
        raise ValueError("Incomplete receipts")
    summary = score(rows)
    old.freeze(
        RESULTS / f"perform{cohort}.json", dict(records=records, calls=calls, summary=summary)
    )
    old.freeze(RESULTS / f"listen{cohort}.json", rows)
    print(summary)


def run(live, billing, cohort="086"):
    import sys

    with patch.multiple(
        sys.modules[__name__],
        OUT=cast.ROOT / f"output/evals/audio{cohort}",
        MEDIA=cast.FIX / f"perform{cohort}",
        LINES={"086": LINES, "087": SCREENED_LINES}[cohort],
    ):
        execute(live, billing, cohort)


def execute(live, billing, cohort):
    OUT.mkdir(exist_ok=True, parents=True)
    MEDIA.mkdir(exist_ok=True)
    order = [(i, k) for i in range(3) for k in PEOPLE]
    random.Random(86086).shuffle(order)
    contract = old.routes.load_contract()
    for m, v in ROSTER[:2]:
        contract[m]["voices"] = [v]
    with (
        (OUT / "lock").open("w") as lock,
        patch.multiple(base, OUT=OUT, MEDIA=MEDIA, ROSTER=ROSTER, script=script),
        base.coordinates(),
        patch.object(old.routes, "load_contract", return_value=contract),
        patch.object(cast.api, "OUT", OUT),
        patch.object(panel.it, "OUT", OUT),
    ):
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        old.freeze(
            cast.FIX / f"perform{cohort}.json",
            dict(
                roster=ROSTER,
                order=order,
                assignments=[script(i, k) for i, k in order],
                rule=RULE,
                schema=Heard.model_json_schema(),
                judges=panel.listener.JUDGES,
                omit=["child", "friend", "employee"],
            ),
        )
        if not billing:
            for i, k in order:
                base.generate(i, k, live)
        if live or billing:
            with patch.multiple(old, ENGINES=[m for m, _ in ROSTER], NOTES=PEOPLE):
                # Generation metadata may lag the audio response. Only poll missing receipts.
                for delay in (0, 10, 20, 30, 60):
                    time.sleep(delay)
                    panel.billing()
                    if all(
                        (OUT / "billing" / (old.stem(i, k) + ".json")).exists()
                        for i, k in order
                        if ROSTER[i][0] != cast.GOOGLE
                    ):
                        break
                else:
                    raise RuntimeError("Billing pending. Resume with --live once available.")
        if billing:
            return
        listen(order, live, cohort)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--live", action="store_true")
    cli.add_argument("--billing", action="store_true")
    cli.add_argument("--round", choices=("086", "087"), default="086")
    args = cli.parse_args()
    run(args.live, args.billing, args.round)
