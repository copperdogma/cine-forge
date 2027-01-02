"""Blind three-take review of the four Neither responses in iteration 076."""

import argparse
import json
import random
from pathlib import Path

from iteration_room import (
    FIX,
    HOME,
    REPORT,
    Session,
    audio,
    current,
    digest,
    publish,
    serve,
    summary,
)

ROOM = HOME.with_name("director-audition076-three")


def rejected():
    snapshot = json.loads(REPORT.with_name("iteration076-blind.json").read_text())
    key = json.loads((HOME / "key.json").read_text())
    session = Session.model_validate_json((HOME / "rating-00000071.json").read_bytes())
    if (
        session.panel != snapshot["panel"]
        or key["panel"] != session.panel
        or session.revision != snapshot["revision"]
        or session.revealed_at
        or digest(REPORT.read_bytes()) != snapshot["source_sha256"]
    ):
        raise ValueError("Wrong blind snapshot")
    ids = {key["cases"][k]["id"] for k, r in session.ratings.items() if r.overall == "neither"}
    if len(ids) != 4 or len(ids) != snapshot["neither_total"]:
        raise ValueError("Expected four rejected scenes")
    return {r["id"]: r for r in json.loads(REPORT.read_text())["cases"] if r["id"] in ids}


def build(home):
    rows = rejected()
    keyfile = home / "key.json"
    if keyfile.exists():
        order = json.loads(keyfile.read_text())["cases"]
    else:
        rng = random.SystemRandom()
        order = {}
        for i, k in enumerate(rng.sample(list(rows), len(rows)), 1):
            order[str(i)] = dict(id=k, selected=rows[k]["selected"], order=rng.sample(range(3), 3))
    if len(order) != 4 or {a["id"] for a in order.values()} != set(rows):
        raise ValueError("Wrong scenes")
    items = []
    for name, arm in order.items():
        r = rows[arm["id"]]
        if sorted(arm["order"]) != [0, 1, 2] or arm["selected"] != r["selected"]:
            raise ValueError("Wrong take mapping")
        files = [(FIX / f"{r['id']}-{i}.wav").read_bytes() for i in range(3)]
        if [digest(f) for f in files] != r["hashes"]:
            raise ValueError("Changed source")
        clips = {mark: audio(files[i]) for mark, i in zip("ABC", arm["order"], strict=True)}
        if len(set(clips.values())) != 3:
            raise ValueError("Duplicate audio")
        items.append(dict(id=name, line=r["line"], brief=r["brief"], clips=clips))
    return publish(home, REPORT, order, items, three=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("build", "serve", "score"))
    cli.add_argument("--home", type=Path, default=ROOM)
    cli.add_argument("--port", type=int, default=8803)
    args = cli.parse_args()
    if args.action == "build":
        print(build(args.home)["panel"])
    elif args.action == "serve":
        serve(args.home, args.port)
    else:
        key = json.loads((args.home / "key.json").read_text())
        print(json.dumps(summary(args.home, key, current(args.home, key)), indent=2))
