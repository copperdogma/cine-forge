"""Summarize a local revision or exported ratings, omitting private notes."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from audition_session import HOME, Session, current


def summarize(rows, session):
    totals = Counter()
    by_arm = defaultdict(Counter)
    for r in rows:
        t = session.ratings.get(r["id"])
        if not t or not (t.revealed or (t.decision and t.blind_call)):
            continue
        rating = t.correction or t
        if t.correction:
            totals["corrected_after_reveal"] += 1
        totals[rating.decision] += 1
        totals["rated"] += 1
        call = rating.blind_call or t.outcome
        if call in {"keep", "retake", "reject"}:
            totals["final_keep" if call == "keep" else "final_reject"] += 1
        if rating.preference is not None and rating.preference <= 2 and rating.decision == "usable":
            totals["usable_personally_disliked"] += 1
        if r["axis"] == "emotion":
            label = rating.emotion
        else:
            label = {"fault": "reject", "usable": "accept"}.get(rating.decision)
        direction = {"keep": "accept", "reject": "reject"}
        scoped = direction.get(rating.blind_call, label)
        if scoped and scoped != "unsure" and r["expected"] and scoped != r["expected"]:
            totals["director_disputes_key"] += 1
        for v in r["reviews"]:
            group = r["axis"] if t.blind_call else r["group"]
            counter = by_arm[" / ".join([group, v["model"], v["arm"]])]
            if t.blind_call:
                counter["blind_calls"] += 1
                counter["matches_blind_call"] += int(v["decision"] == direction[t.blind_call])
                counter["matches_latest_call"] += int(v["decision"] == scoped)
            if label and label != "unsure":
                counter["compared"] += 1
                counter["matches_rating"] += int(label == v["decision"])
                counter["corrected_comparisons"] += int(t.correction is not None)
                if label in {"accept", "reject"}:
                    counter["director_" + label] += 1
                    counter["missed_fault"] += int(label == "reject" and v["decision"] == "accept")
                    counter["rejected_usable"] += int(
                        label == "accept" and v["decision"] == "reject"
                    )
            critique = t.reviews.get(v["id"])
            if critique:
                if critique.verdict:
                    counter["verdict_" + critique.verdict] += 1
                if critique.evidence:
                    counter["reason_" + critique.evidence] += 1
    return dict(panel=session.panel, revision=session.revision, counts=totals, by_listener=by_arm)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--home", type=Path, default=HOME)
    p.add_argument("--export", type=Path)
    args = p.parse_args()
    key = json.loads((args.home / "key.json").read_text())
    if args.export:
        data = json.loads(args.export.read_text())
        data.pop("cases", None)
        session = Session.model_validate(data)
    else:
        session = current(args.home, key)
    if session.panel != key["panel"] or any(
        k not in key["cases"] or not t.reviews.keys() <= set(key["cases"][k])
        for k, t in session.ratings.items()
    ):
        raise ValueError("Invalid panel or listener assignment")
    print(
        json.dumps(summarize(json.loads((args.home / "cases.json").read_text()), session), indent=2)
    )


if __name__ == "__main__":
    main()
