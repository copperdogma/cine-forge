"""Two-pass review of expressive range and within-take voice continuity."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Literal

import room081 as room
import score083
from audition_session import Strict
from pydantic import Field
from room080 import Decision

HOME = room.ROOT / "output/evals/director-audition083"
ASSETS = room.ROOT / "benchmarks/room083"
SPECIAL = {"flat", "unclear"}


class Impression(Strict):
    tones: dict[str, Literal["subtle", "moderate", "strong"] | None] = Field(default_factory=dict)
    primary: str | None = None
    acting: Decision | None = None
    note: str = Field(default="", max_length=3000)

    def valid_labels(self, labels):
        if not self.tones.keys() <= labels.keys():
            return False
        if self.tones.keys() & SPECIAL:
            return len(self.tones) == 1 and self.primary is None and not any(self.tones.values())
        return self.primary is None or self.primary in self.tones

    def complete(self, labels):
        return bool(
            self.valid_labels(labels)
            and self.acting
            and self.tones
            and (self.tones.keys() & SPECIAL or all(self.tones.values()))
        )


class Guided(room.Guided):
    drift: Decision | None = None


class Session(room.Session):
    ratings: dict[str, Impression]
    guided: dict[str, Guided]


def complete(s, key, phase="guided"):
    first = s.ratings.keys() == key["order"]["blind"].keys() and all(
        t.complete(key["tones"]) for t in s.ratings.values()
    )
    return (
        first
        if phase == "blind"
        else first
        and s.guided.keys() == key["order"]["guided"].keys()
        and all(t.voice and t.direction and t.action and t.drift for t in s.guided.values())
    )


def detail(r, blind_id, labels):
    score083.verify_reviews(r["reviews"])
    reviews = [
        dict(
            model=v["model"],
            tones=v["tones"],
            acting=v["acting"],
            voice=v["voice"],
            direction=v["met"],
            drift=v["drift"],
            evidence=v["blind_evidence"] + " " + v["evidence"],
        )
        for v in r["reviews"]
    ]
    return dict(
        blind_id=blind_id,
        reviews=reviews,
        **{
            k: r[k]
            for k in ("model", "voice", "tone", "arm", "scene", "direction", "context", "group")
        },
    )


def score(s, key, details):
    if s.panel != key["panel"] or not complete(s, key) or details.keys() != s.guided.keys():
        raise ValueError("Incomplete or invalid panel")
    result = {group: {} for group in room.GROUPS}
    matches = defaultdict(dict)
    counts = defaultdict(Counter)
    labels = defaultdict(Counter)
    for i, d in details.items():
        group = d["group"]
        t = s.ratings[d["blind_id"]]
        u = s.guided[i]
        preset = d["model"] + "/" + d["voice"]
        matches[preset, d["scene"]][d["arm"]] = score083.DRIFT[u.drift]
        c = counts[preset + "/" + d["arm"]]
        for axis in ("voice", "direction", "drift", "action"):
            c[axis + "_" + getattr(u, axis)] += 1
        c["acting_" + t.acting] += 1
        c["multiple"] += len(t.tones) > 1
        for name, tones in [("director", t.tones)] + [
            (v["model"], v["tones"]) for v in d["reviews"]
        ]:
            levels = labels[name + "/" + d["tone"]]
            levels["unclear" if "unclear" in tones else tones.get(d["tone"], "absent")] += 1
        for v in d["reviews"]:
            axes = result[group].setdefault(v["model"], {})
            for axis in ("acting", "voice", "direction", "drift"):
                human = t.acting if axis == "acting" else getattr(u, axis)
                room.tally(axes, axis, human, v[axis])
    transitions = defaultdict(Counter)
    for (preset, _), pair in matches.items():
        transitions[preset][pair["front"] + "→" + pair["middle"]] += 1
    return dict(**result, by_preset=counts, drift_transitions=transitions, target_intensity=labels)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("build", "serve", "score", "check"))
    parser.add_argument("--home", type=Path, default=HOME)
    parser.add_argument("--port", type=int, default=8809)
    args = parser.parse_args()
    home = args.home
    report = score083.REPORT
    score083.verify_panel(json.loads(report.read_text()))
    if args.action == "build":
        print(room.build(home, report, detail))
        return
    if not (home / "key.json").exists():
        raise ValueError("Build the panel first")
    panel = room.materialize(home, report, detail)
    key, details, _ = panel
    s = room.current(home, key, Session)
    if args.action == "serve":
        room.serve_panel(
            home,
            args.port,
            panel,
            room.html(ASSETS),
            "cineforge-audition083.json",
            Session,
            complete,
            score,
        )
    elif args.action == "check":
        print(len(details), "performances", s.phase, s.revision, "revisions")
    elif complete(s, key):
        result = room.summary(home, key, details, s, score)
        if result:
            result.pop("details")
        print(
            json.dumps(
                result or dict(blind=score(s, key, details), blind_revision=s.revision), indent=2
            )
        )
    else:
        print("Awaiting ratings")


if __name__ == "__main__":
    main()
