"""Blind, one-pass plausibility check against the director's brief."""

import argparse
import json
import random
from pathlib import Path

import room081 as room
from room084 import ASSETS, Session, complete

HOME = room.ROOT / "output/evals/director-audition090"
REPORT = room.ROOT / "benchmarks/results/listen090.json"
LABELS = {"accept": "Yes", "unsure": "Unsure", "reject": "No"}


def details(row):
    if row["judges"].keys() != {"astra", "neon"}:
        raise ValueError("Both independent judges required")
    if not all(row[k].strip() for k in ("line", "context", "direction", "cue", "tier")):
        raise ValueError("Incomplete scene brief")
    reviews = []
    for name, judgment in row["judges"].items():
        if not judgment["evidence"].strip() or any(
            judgment[k] not in LABELS for k in ("words", "technical", "plausible")
        ):
            raise ValueError("Invalid judge response")
        reviews.append(dict(model=name.title(), answer=LABELS[judgment["plausible"]], **judgment))
    return dict(cue=row["cue"], tier=row["tier"], reviews=reviews)


def materialize(home, build=False, report=REPORT):
    raw = report.read_bytes()
    data = json.loads(raw)
    rows = {row["id"]: row for row in data}
    if len(data) != 9 or len(rows) != 9:
        raise ValueError("Expected nine distinct recordings")
    path = home / "key.json"
    prev = json.loads(path.read_text()) if path.exists() else None
    if prev is None:
        if not build:
            raise ValueError("Build the audition first")
        ids = list(rows)
        random.SystemRandom().shuffle(ids)
        order = {str(n): k for n, k in enumerate(ids, 1)}
    else:
        order = prev["order"]["blind"]
    if list(order) != [str(i) for i in range(1, 10)] or set(order.values()) != rows.keys():
        raise ValueError("Panel changed")
    key = dict(
        panel=room.digest(raw + json.dumps(order).encode()),
        single=True,
        order=dict(blind=order, guided=order),
        tones={},
        kinds=dict.fromkeys(order, "plausible"),
    )
    if prev is not None and prev != key:
        raise ValueError("Changed panel")
    pages, answers = [], {}
    for i, k in order.items():
        row = rows[k]
        pages.append(
            dict(
                id=i,
                kind="plausible",
                line=row["line"],
                context=row["context"],
                direction=row["direction"],
                clip=room.clip(row, "path", "id"),
            )
        )
        answers[i] = details(row)
    if prev is None:
        home.mkdir(parents=True, exist_ok=True)
        with path.open("x") as f:
            json.dump(key, f)
    return key, answers, dict(blind=pages, guided=pages)


def score(s, key, answers):
    if not complete(s, key) or s.ratings.keys() != answers.keys():
        raise ValueError("Incomplete panel")
    counts = {}
    for i, info in answers.items():
        for review in info["reviews"]:
            room.tally(counts, review["model"], s.ratings[i].decision, review["plausible"])
    for tally in counts.values():
        tally.pop("wrong_tone")
    return counts


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=("build", "check", "serve", "score"))
    cli.add_argument("--home", type=Path, default=HOME)
    cli.add_argument("--port", type=int, default=8815)
    args = cli.parse_args()
    panel = materialize(args.home, args.action == "build")
    key, answers, _ = panel
    s = room.current(args.home, key, Session)
    if args.action == "serve":
        room.serve_panel(
            args.home,
            args.port,
            panel,
            room.html(ASSETS),
            "cineforge-audition090.json",
            Session,
            complete,
            score,
        )
    elif args.action == "score" and complete(s, key):
        result = room.summary(args.home, key, answers, s, score)
        if result:
            result.pop("details")
        print(
            json.dumps(
                result or dict(blind=score(s, key, answers), blind_revision=s.revision), indent=2
            )
        )
    else:
        rated = sum(bool(r.decision) for r in s.ratings.values())
        print(len(answers), "cards", s.phase, s.revision, "revisions", rated, "rated")


if __name__ == "__main__":
    main()
