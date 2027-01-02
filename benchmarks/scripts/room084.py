"""Single pass over a deliberately varied, disagreement-enriched sample."""

import argparse
import json
import random
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from typing import Literal

import listen084 as listener
import perform084 as e
import room081 as room
import score084
from audition_session import Strict
from pydantic import Field
from room083 import SPECIAL, Impression

ASSETS = room.ROOT / "benchmarks/room084"
HOME = room.ROOT / "output/evals/director-audition084"
KINDS = ("range", "direction", "continuity")


class Rating(Strict):
    tones: dict[str, Literal["subtle", "moderate", "strong"] | None] = Field(default_factory=dict)
    primary: str | None = None
    decision: room.Decision | None = None
    note: str = Field(default="", max_length=3000)

    def valid_labels(self, labels):
        return Impression(tones=self.tones, primary=self.primary).valid_labels(labels)

    def done(self, kind):
        if kind == "range":
            return (
                self.decision is None
                and bool(self.tones)
                and all(k in SPECIAL or strength for k, strength in self.tones.items())
            )
        return self.decision is not None and not self.tones and self.primary is None


class Session(room.Session):
    ratings: dict[str, Rating]
    guided: dict = Field(default_factory=dict, max_length=0)


def complete(s, key, phase=None):
    return (
        s.panel == key["panel"]
        and s.ratings.keys() == key["kinds"].keys()
        and all(
            r.valid_labels(key["tones"]) and r.done(key["kinds"][i]) for i, r in s.ratings.items()
        )
    )


def gap(r):
    a, b = r["reviews"]
    if r["kind"] != "range":
        x, y = a["decision"], b["decision"]
        return 0 if x == y else 2 if "unsure" in (x, y) else 4
    x, y = [v["tones"].get(r["key"]) for v in (a, b)]
    if bool(x) != bool(y):
        return 3
    if x != y:
        return 2
    return 0


def variety(r):
    if r["kind"] == "range":
        return r["i"] % 3
    if r["kind"] == "direction":
        return r["key"]
    return r["i"] // 2


def select(cases):
    chosen = []
    for kind in KINDS:
        by_script = defaultdict(list)
        for r in cases:
            if r["kind"] == kind:
                by_script[variety(r)].append(r)
        if len(by_script) != 3:
            raise ValueError("Expected three scripts")

        def rank(trio):
            splits = [gap(r) for r in trio]
            presets = {r["i"] for r in trio}
            return (
                0 < sum(bool(x) for x in splits) < 3,
                max(splits),
                any(r["key"] == "delighted" for r in trio),
                sum(splits),
                sum(
                    r["kind"] == "continuity"
                    and all(not score084.metrics(r, v)["joint"] for v in r["reviews"])
                    for r in trio
                ),
                sum(
                    r["kind"] == "range"
                    and all(score084.metrics(r, v)["joint"] for v in r["reviews"])
                    for r in trio
                ),
                any(
                    r["kind"] == "range"
                    and all("strong" in v["tones"].values() for v in r["reviews"])
                    for r in trio
                ),
                len({r["i"] % 2 for r in trio}),
                len({r["i"] // 2 for r in trio}),
                sum(
                    r["kind"] == "continuity"
                    and r["key"] == "same"
                    and e.ROSTER[r["i"]][1] == "george"
                    for r in trio
                ),
                len(presets | {r["i"] for r in chosen}),
                len(presets),
            )

        def eligible(trio, kind=kind):
            if kind == "range":
                return len({r["key"] for r in trio}) == 3
            if kind == "continuity":
                return len({r["key"] for r in trio}) == 2
            return True

        chosen.extend(max(filter(eligible, product(*by_script.values())), key=rank))
    if len({x for r in chosen for x in r["clips"]}) != 12:
        raise ValueError("Repeated clip")
    return chosen


def details(r):
    kind, k, i = r["kind"], r["key"], r["i"]
    model, voice = e.ROSTER[i]
    if kind == "range":
        target = f"Requested {e.LABELS[k].lower()} delivery · {e.RANGE[k][0]} intensity"
    elif kind == "direction":
        target = e.SCENES[k][2]
    else:
        target = "Same stock voice" if k == "same" else "Different stock voices"
        if k == "switch":
            voice += " / " + e.ROSTER[i ^ 1][1]
    reviews = []
    for v in r["reviews"]:
        if kind == "range":
            answer = ", ".join(
                e.LABELS[x] + (f" ({y})" if y else "") for x, y in v["tones"].items()
            )
        else:
            answer = {"accept": "Yes", "reject": "No", "unsure": "Unsure"}[v["decision"]]
        reviews.append(dict(model=v["model"], answer=answer, evidence=v["evidence"]))
    return dict(model=model, voice=voice, target=target, reviews=reviews)


def materialize(home, build=False, sample=select, describe=details):
    raw = e.REPORT.read_bytes()
    data = json.loads(raw)
    score084.verify_panel(data)
    if data["cases"] != listener.assemble(data["calls"]):
        raise ValueError("Review assignment mismatch")
    rows = {r["id"]: r for r in sample(data["cases"])}
    path = home / "key.json"
    prev = json.loads(path.read_text()) if path.exists() else None
    if prev is None:
        if not build:
            raise ValueError("Build the audition first")
        order = {}
        rng = random.SystemRandom()
        for kind in KINDS:
            group = [k for k, r in rows.items() if r["kind"] == kind]
            rng.shuffle(group)
            for k in group:
                order[str(len(order) + 1)] = k
    else:
        order = prev["order"]["blind"]
    if list(order) != [str(i) for i in range(1, 10)] or set(order.values()) != rows.keys():
        raise ValueError("Panel changed")
    key = dict(
        panel=room.digest(raw + json.dumps(order).encode()),
        single=True,
        order=dict(blind=order, guided=order),
        tones=e.LABELS,
        kinds={i: rows[k]["kind"] for i, k in order.items()},
    )
    if prev is not None and prev != key:
        raise ValueError("Changed panel")
    pages = []
    answers = {}
    for i, k in order.items():
        r = rows[k]
        clips = [data["recordings"][x] for x in r["clips"]]
        card = dict(id=i, kind=r["kind"], clip=room.clip(clips[0], "file", "sha256"))
        if r["kind"] == "continuity":
            card.update(baseline=room.clip(clips[1], "file", "sha256"))
        else:
            card.update(line=clips[0]["line"])
        if r["kind"] == "direction":
            card.update(context=e.SCENES[r["key"]][1], direction=e.SCENES[r["key"]][2])
        pages.append(card)
        answers[i] = describe(r)
    if prev is None:
        home.mkdir(parents=True, exist_ok=True)
        with path.open("x") as f:
            json.dump(key, f)
    return key, answers, dict(blind=pages, guided=pages)


def score(s, key, details):
    if not complete(s, key):
        raise ValueError("Incomplete")
    counts = defaultdict(Counter)
    rows = {r["id"]: r for r in listener.p.read(e.REPORT)["cases"]}
    for i, id_ in key["order"]["blind"].items():
        r = rows[id_]
        t = s.ratings[i]
        for v in r["reviews"]:
            c = counts[r["kind"] + "/" + v["model"]]
            if r["kind"] == "range":
                if "unclear" in t.tones:
                    c["human_unsure"] += 1
                    continue
                c["shared_labels"] += len(t.tones.keys() & v["tones"].keys())
                c["label_union"] += len(t.tones.keys() | v["tones"].keys())
                for label in (t.tones.keys() & v["tones"].keys()) - SPECIAL:
                    c["strength_comparisons"] += 1
                    c["strength_matches"] += t.tones[label] == v["tones"][label]
            else:
                c[t.decision + "→" + v["decision"]] += 1
    return counts


def main(
    home=HOME, port=8810, filename="cineforge-audition084.json", sample=select, describe=details
):
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=("build", "serve", "check", "score"))
    cli.add_argument("--home", type=Path, default=home)
    cli.add_argument("--port", type=int, default=port)
    args = cli.parse_args()
    panel = materialize(args.home, args.action == "build", sample, describe)
    key, answers, _ = panel
    s = room.current(args.home, key, Session)
    if args.action == "serve":
        room.serve_panel(
            args.home,
            args.port,
            panel,
            room.html(ASSETS),
            filename,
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
        print(len(answers), "cards", s.phase, s.revision, "revisions")


if __name__ == "__main__":
    main()
