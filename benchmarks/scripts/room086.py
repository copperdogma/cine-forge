"""Blind audience recognition, with the setting and listener judgments held back."""

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Literal

import audience086
import room081 as room
from audition_session import Strict
from pydantic import Field

HOME = room.ROOT / "output/evals/director-audition086"
REPORT = room.ROOT / "benchmarks/results/listen086.json"
LABELS = {
    "child": "A frightened six-year-old",
    "friend": "A close adult friend",
    "employee": "An employee who made a costly mistake",
    "parent": "A dying parent",
    "unsure": "Unsure",
}
CONTEXTS = {
    "neutral": "Neutral and conversational",
    "sad": "Moderately sad",
    "warm": "Warm and cheerful",
}
AUDIENCES = set(LABELS) - {"unsure"}
OMIT = {0: "child", 1: "friend", 2: "employee"}


class Rating(Strict):
    decision: Literal["child", "friend", "employee", "parent", "unsure"] | None = None
    note: str = Field(default="", max_length=3000)

    def valid_labels(self, labels):
        return self.decision is None or self.decision in labels


class Session(room.Session):
    ratings: dict[str, Rating]
    guided: dict = Field(default_factory=dict, max_length=0)


def complete(s, key, phase=None):
    return (
        s.panel == key["panel"]
        and s.ratings.keys() == key["order"]["blind"].keys()
        and all(r.decision in LABELS for r in s.ratings.values())
    )


def select(rows):
    audience086.score(rows)
    return {r["id"]: r for r in rows if r["target"] != OMIT[r["group"]]}


def select_contexts(rows):
    expected = {(context, target) for context in CONTEXTS for target in AUDIENCES}
    if (
        len(rows) != len(expected)
        or len({r["id"] for r in rows}) != len(rows)
        or {(r["context"], r["target"]) for r in rows} != expected
        or any(type(r["selected"]) is not bool for r in rows)
    ):
        raise ValueError("Expected four distinct audience recordings per context")
    selected = {r["id"]: r for r in rows if r["selected"]}
    if (
        Counter(r["context"] for r in selected.values()) != dict.fromkeys(CONTEXTS, 3)
        or {r["target"] for r in selected.values()} != AUDIENCES
    ):
        raise ValueError("Expected all audiences and three cards per context")
    return selected


def distribution(review):
    p = review.get("probabilities", {})
    if (
        review["choice"] not in AUDIENCES
        or set(p) != AUDIENCES
        or any(type(v) is not int or not 0 <= v <= 100 for v in p.values())
        or sum(p.values()) != 100
    ):
        raise ValueError("Invalid forced choice or probabilities")
    leaders = [k for k, v in p.items() if v == max(p.values())]
    return dict(probabilities=p, top=leaders[0] if len(leaders) == 1 else "tie")


def details(row):
    reviews = []
    if row["judges"].keys() != {"astra", "neon"}:
        raise ValueError("Expected two listeners")
    for name, review in row["judges"].items():
        choice = review["choice"]
        if choice not in LABELS or not review["evidence"].strip():
            raise ValueError("Invalid review")
        reviews.append(
            dict(
                model=name.title(),
                answer=LABELS[choice],
                choice=choice,
                evidence=review["evidence"],
            )
        )
        if "context" in row:
            reviews[-1].update(distribution(review))
    info = dict(target=row["target"], audience=LABELS[row["target"]], reviews=reviews)
    if "context" in row:
        info.update(context=CONTEXTS[row["context"]])
    return info


def materialize(home, build=False, report=REPORT):
    raw = report.read_bytes()
    if report.name == "listen089.json":
        rows = select_contexts(json.loads(raw))
    elif report.name == "listen087.json":
        data = json.loads(raw)
        audience086.score(data)
        rows = {r["id"]: r for r in audience086.clean_performances(data)}
    else:
        rows = select(json.loads(raw))
    path = home / "key.json"
    prev = json.loads(path.read_text()) if path.exists() else None
    if prev is None:
        if not build:
            raise ValueError("Build the audition first")
        ids = list(rows)
        random.SystemRandom().shuffle(ids)
        order = {str(i): k for i, k in enumerate(ids, 1)}
    else:
        order = prev["order"]["blind"]
    if list(order) != [str(i) for i in range(1, 10)] or set(order.values()) != rows.keys():
        raise ValueError("Panel changed")
    answers, pages, seen = {}, [], set()
    for i, k in order.items():
        row = rows[k]
        wav = (room.ROOT / row["path"]).resolve()
        if not wav.is_relative_to(room.ROOT.resolve()) or wav.suffix != ".wav":
            raise ValueError("Invalid audio path")
        data = wav.read_bytes()
        if room.digest(data) != k:
            raise ValueError("Changed recording")
        audio = room.audio(data)
        fingerprint = room.digest(audio.encode())
        if fingerprint in seen:
            raise ValueError("Repeated clip")
        seen.add(fingerprint)
        pages.append(dict(id=i, kind="audience", clip=audio))
        answers[i] = details(row)
    panel = room.digest(raw + json.dumps([order, pages, LABELS]).encode())
    key = dict(panel=panel, single=True, order=dict(blind=order, guided=order), tones=LABELS)
    if prev is not None and prev != key:
        raise ValueError("Changed panel")
    if prev is None:
        home.mkdir(parents=True, exist_ok=True)
        with path.open("x") as f:
            json.dump(key, f)
    return key, answers, dict(blind=pages, guided=pages)


def choices(row):
    yield "instruction", row["target"]
    for review in row["reviews"]:
        name = review["model"]
        if "probabilities" in review:
            yield name + " forced", review["choice"]
            yield name + " probability", review["top"]
        else:
            yield name, review["choice"]


def score(s, key, answers):
    if not complete(s, key) or answers.keys() != s.ratings.keys():
        raise ValueError("Incomplete panel")
    counts = defaultdict(Counter)
    for i, row in answers.items():
        human = s.ratings[i].decision
        counts["director"][human] += 1
        if human == "unsure":
            continue
        for name, choice in choices(row):
            counts[name]["decisive_director"] += 1
            counts[name]["matches"] += choice == human
            counts[name]["abstained"] += choice == "unsure"
            if "context" in row:
                counts[name]["ties"] += choice == "tie"
                counts[name]["disagreements"] += choice not in (human, "tie")
            counts[name][human + "→" + choice] += 1
    return counts


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=("build", "serve", "check", "score"))
    cli.add_argument("--home", type=Path)
    cli.add_argument("--round", choices=("086", "087", "089"), default="086")
    cli.add_argument("--port", type=int)
    args = cli.parse_args()
    args.home = args.home or HOME.with_name(f"director-audition{args.round}")
    args.port = args.port or {"086": 8812, "087": 8813, "089": 8814}[args.round]
    panel = materialize(
        args.home, args.action == "build", REPORT.with_name(f"listen{args.round}.json")
    )
    key, answers, _ = panel
    s = room.current(args.home, key, Session)
    if args.action == "serve":
        room.serve_panel(
            args.home,
            args.port,
            panel,
            room.html(room.ROOT / "benchmarks/room084"),
            f"cineforge-audition{args.round}.json",
            Session,
            complete,
            score,
        )
    elif args.action == "score" and complete(s, key):
        result = room.summary(args.home, key, answers, s, score)
        print(
            json.dumps(
                result or dict(blind=score(s, key, answers), blind_revision=s.revision), indent=2
            )
        )
    else:
        print(
            len(answers),
            "cards",
            s.phase,
            s.revision,
            "revisions",
            sum(bool(x.decision) for x in s.ratings.values()),
            "rated",
        )


if __name__ == "__main__":
    main()
