"""Separate performance quality, stopping decisions and comparative preference."""

import json
import random
from collections import Counter
from typing import Literal

from audition_session import Strict
from iteration_room import FIX, REPORT, ROOT, audio, digest
from pydantic import Field

HOME = ROOT / "output/evals/director-audition077"
MANIFEST = FIX.with_name("solo077.json")
LETTERS = "ABC"


class Rating(Strict):
    quality: int | None = Field(default=None, ge=1, le=5)
    action: Literal["keep", "try", "reject"] | None = None
    note: str = Field(default="", max_length=3000)


class Choice(Strict):
    pick: Literal["A", "B", "C", "tie", "none"] | None = None
    note: str = Field(default="", max_length=3000)


class Session(Strict):
    panel: str
    revision: int = Field(ge=0)
    phase: Literal["solo", "compare", "revealed"]
    current: str
    ratings: dict[str, Rating]
    choices: dict[str, Choice]


def assign(rows, rng):
    # Insert repeats far from the original and other readings of the same line.
    ids = list(rows)
    orders = {k: rng.sample(range(3), 3) for k in ids}
    schedule = []
    for j in range(3):
        batch = rng.sample(ids, len(ids))
        if schedule:
            recent = [k for k, _ in schedule[-3:]]
            batch.sort(key=lambda k: k in recent)
        schedule.extend((k, orders[k][j]) for k in batch)
    repeats = rng.sample(ids, 4)
    for k in repeats:
        slots = [
            pos
            for pos in range(12, len(schedule) + 1)
            if pos - schedule.index((k, orders[k][0])) >= 11
            and all(scene != k for scene, _ in schedule[pos - 3 : pos + 3])
        ]
        if not slots:
            # The third round may cluster the few remaining positions for this scene.
            slots = [
                pos
                for pos in range(18, len(schedule) + 1)
                if all(scene != k for scene, _ in schedule[pos - 1 : pos + 1])
            ]
        schedule.insert(rng.choice(slots), (k, orders[k][0]))
    solo = {str(i): dict(scene=k, take=j) for i, (k, j) in enumerate(schedule, 1)}
    compare = {
        str(i): dict(scene=k, order=rng.sample(range(3), 3))
        for i, k in enumerate(rng.sample(ids, 8), 1)
    }
    return dict(solo=solo, compare=compare)


def materialize(home, *, manifest=MANIFEST, report=REPORT, media=FIX):
    source = json.loads(manifest.read_text())
    if source["report"] != digest(report.read_bytes()):
        raise ValueError("Different base run")
    rows = {r["id"]: r for r in json.loads(report.read_text())["cases"]}
    if (
        len(rows) != 8
        or [dict(id=k, hashes=r["hashes"]) for k, r in rows.items()] != source["cases"]
    ):
        raise ValueError("Unexpected source panel")
    file = home / "key.json"
    if file.exists():
        order = json.loads(file.read_text())["order"]
    else:
        order = assign(rows, random.SystemRandom())
    panel = digest(json.dumps([source, order], sort_keys=True).encode())
    key = dict(panel=panel, order=order)
    if file.exists() and json.loads(file.read_text()) != key:
        raise ValueError("Panel drift")
    clips = {}
    for k, row in rows.items():
        for j, h in enumerate(row["hashes"]):
            raw = (media / f"{k}-{j}.wav").read_bytes()
            if digest(raw) != h:
                raise ValueError("Changed recording")
            clips[k, j] = audio(raw)
    if len(set(clips.values())) != 24:
        raise ValueError("Duplicate source")
    pages = {}
    for phase, sequence in order.items():
        items = []
        for i, a in sequence.items():
            k = a["scene"]
            row = rows[k]
            positions = a["order"] if phase == "compare" else [a["take"]]
            takes = {letter: clips[k, j] for letter, j in zip(LETTERS, positions, strict=False)}
            items.append(dict(id=i, line=row["line"], brief=row["brief"], clips=takes))
        pages[phase] = items
    return key, rows, pages


def complete(session, key, phase):
    answers = session.ratings if phase == "solo" else session.choices
    if answers.keys() != key["order"][phase].keys():
        return False
    if phase == "solo":
        return all(t.quality and t.action for t in answers.values())
    return all(t.pick for t in answers.values())


def score(s, key, rows):
    if s.panel != key["panel"] or not all(complete(s, key, p) for p in ("solo", "compare")):
        raise ValueError("Incomplete review")
    first = {}
    repeats = []
    recognition = Counter()
    qualities = Counter()
    actions = Counter()
    for i, arm in key["order"]["solo"].items():
        k, j = arm["scene"], arm["take"]
        rating = s.ratings[i]
        if (k, j) in first:
            prev = first[k, j]
            repeats.append(
                dict(
                    scene=k,
                    take=j,
                    quality=[prev.quality, rating.quality],
                    action=[prev.action, rating.action],
                )
            )
            continue
        first[k, j] = rating
        qualities[rating.quality] += 1
        actions[rating.action] += 1
        decision = rows[k]["reviews"][j]["decision"]
        if decision not in ("accept", "reject", "unsure"):
            raise ValueError("Invalid critic verdict")
        usable = rating.action != "reject"
        if decision == "unsure":
            recognition["unsure"] += 1
        elif (decision == "accept") == usable:
            recognition["matches"] += 1
        else:
            recognition["false_rejects" if usable else "false_accepts"] += 1
    details = {}
    counts = Counter()
    for i, arm in key["order"]["compare"].items():
        k, order = arm["scene"], arm["order"]
        system = LETTERS[order.index(rows[k]["selected"])]
        usable = [
            letter
            for letter, j in zip(LETTERS, order, strict=True)
            if first[k, j].action != "reject"
        ]
        pick = s.choices[i].pick
        counts["usable_scenes"] += bool(usable)
        counts["alternates"] += bool(usable and system not in usable)
        counts["selected_usable"] += system in usable
        counts["decisive"] += pick in LETTERS
        counts["favourite_matches"] += pick == system
        counts["favourite_previously_rejected"] += pick in LETTERS and pick not in usable
        counts["none"] += pick == "none"
        counts["ties"] += pick == "tie"
        counts["all_rejected"] += not usable
        counts["none_despite_usable"] += bool(usable and pick == "none")
        details[i] = dict(
            system=system,
            original=LETTERS[order.index(0)],
            usable=usable,
            scene=k,
            choice=pick,
            order=order,
        )
    return dict(
        revision=s.revision,
        scenes=len(details),
        selected_usable_rate=counts["selected_usable"] / len(details),
        total_takes=len(first),
        **counts,
        details=details,
        recognized=recognition["matches"],
        recognition=dict(recognition),
        qualities=dict(qualities),
        actions=dict(actions),
        repeats=len(repeats),
        repeat_pairs=repeats,
        retry_at_same_quality=sum(
            r["quality"][0] == r["quality"][1] and set(r["action"]) == {"keep", "try"}
            for r in repeats
        ),
        threshold_crossings=sum(
            ("reject" in r["action"]) and len(set(r["action"])) == 2 for r in repeats
        ),
        repeat_action_changes=sum(a != b for a, b in (r["action"] for r in repeats)),
        repeat_quality_changes=sum(a != b for a, b in (r["quality"] for r in repeats)),
    )
