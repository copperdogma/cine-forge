"""Local paired human comparison. Never include notes or blind assignment in the aggregate."""

import argparse
import json
from collections import Counter, defaultdict

import room081 as room
import score082 as score

HOME = room.ROOT / "output/evals/director-audition082"


def compare(session, key, details, rows):
    if session.panel != key["panel"] or not room.complete(session, key):
        raise ValueError("Finish both passes before scoring")
    paired = defaultdict(dict)
    by_arm = defaultdict(Counter)
    judges = defaultdict(Counter)
    for i, id_ in key["order"]["guided"].items():
        r = rows[id_]
        t = session.guided[i]
        first = session.ratings[details[i]["blind_id"]]
        pair = paired[r["model"], r["voice"], r["tone"]]
        arm = r["arm"]
        pair[arm] = t
        for bucket in ("all", r["model"], r["group"]):
            counts = by_arm[f"{bucket}/{arm}"]
            counts["action_" + t.action] += 1
            counts["direction_" + t.direction] += 1
            counts["acting_" + first.acting] += 1
            counts["voice_" + t.voice] += 1
            counts["tone_match"] += first.tone == r["tone"]
        for name, field in score.JUDGING.items():
            for review in r[field]:
                judges[review["model"] + "/" + name][t.direction + "→" + review["met"]] += 1
    changes = defaultdict(Counter)
    for (m, _, _), pair in paired.items():
        for category in ("action", "direction"):
            before, after = (getattr(pair[k], category) for k in score.ARMS)
            for bucket in ("all", m):
                changes[bucket + "/" + category][before + "→" + after] += 1
    return dict(
        revision=session.revision, by_arm=by_arm, short_to_rich=changes, director_to_judge=judges
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--home", type=room.Path, default=HOME)
    parser.add_argument("--revision", type=int)
    args = parser.parse_args()
    key, details, _ = room.materialize(args.home, score.REPORT)
    s = room.current(args.home, key)
    if args.revision is not None:
        s = room.Session.model_validate_json(
            (args.home / f"rating-{args.revision:08}.json").read_bytes()
        )
    elif s.phase == "revealed":
        for f in sorted(args.home.glob("rating-????????.json")):
            s = room.Session.model_validate_json(f.read_bytes())
            if s.phase == "revealed":
                break
    data = score.panel.read(score.REPORT)
    score.verify_panel(data)
    score.verify_assignments(data)
    result = compare(s, key, details, {r["id"]: r for r in data["cases"]})
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
