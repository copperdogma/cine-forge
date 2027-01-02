"""Score verified responses separately against engineering truth and local judgments."""

import argparse
import json
from collections import defaultdict
from statistics import mean

from audio_listener import Verdict, digest
from audition_session import HOME, Session
from director_listening import FIX, MODELS, PROMPTS, ROOT

REVISION = HOME / "rating-00000579.json"
PANEL = "a47286ead3a4bdcae37b0eff5dac3831fe38217bc48301832ae5327a9b295793"
RESULTS = ROOT / "benchmarks/results"


def labels(session):
    # Only the local analysis reads any user data. No text or identities in prompts.
    if session.panel != PANEL or session.revision != 579:
        raise ValueError("Wrong director panel or revision")
    final = {}
    usable = {}
    for k, t in session.ratings.items():
        if not k.startswith("trial-") or not t.revealed:
            continue
        if t.outcome not in {"keep", "reject", "retake"}:
            raise ValueError("Incomplete director ratings")
        final[k] = {"keep": "accept", "reject": "reject", "retake": "reject"}[t.outcome]
        verdict = (t.correction or t).decision
        if verdict != "unsure":
            usable[k] = {"usable": "accept", "fault": "reject"}[verdict]
    if len(final) != 6:
        raise ValueError("Incomplete director ratings")
    return final, usable


def groups(stage, key, report):
    if report["panel"] != digest(key.read_bytes()):
        raise ValueError("Panel mismatch")
    frozen = json.loads(key.read_text())
    if frozen["prompts"] != PROMPTS or tuple(frozen["models"]) != MODELS:
        raise ValueError("Changed prompt or judge")
    rows = frozen["cases"]
    cases = {row["id"]: row for row in rows}
    if len(cases) != len(rows) or len(cases) != (28 if stage == "regression" else 6):
        raise ValueError("Panel coverage")
    expected = (
        {(MODELS[0], "revised")}
        if stage == "regression"
        else {(m, a) for m in MODELS for a in PROMPTS}
    )
    seen = set()
    result = defaultdict(dict)
    for entry in report["results"]:
        pair = entry["model"], entry["arm"]
        k = entry["id"]
        if (
            pair not in expected
            or k not in cases
            or k in result[pair]
            or not entry["response_id"]
            or entry["response_id"] in seen
            or cases[k]["axis"] != entry["axis"]
        ):
            raise ValueError("Unknown or repeated response")
        verdict = Verdict(decision=entry["decision"], evidence=entry["evidence"])
        is_edit = verdict.decision in {"accept", "reject", "unsure"}
        if is_edit == (entry["axis"] == "emotion"):
            raise ValueError("Verdict outside requested task")
        seen.add(entry["response_id"])
        result[pair][k] = entry
    if result.keys() != expected or any(group.keys() != cases.keys() for group in result.values()):
        raise ValueError("Incomplete matrix")
    return cases, result


def stats(entries, truth):
    valid = [(r["decision"], truth[k]) for k, r in entries.items() if k in truth]
    return dict(
        n=len(valid),
        matches=sum(a == b for a, b in valid),
        false_accepts=sum(a == "accept" and b == "reject" for a, b in valid),
        false_rejects=sum(a == "reject" and b == "accept" for a, b in valid),
        unsure=sum(a == "unsure" for a, b in valid),
    )


def score(stage, session=None):
    path = RESULTS / f"listening074-{stage}.json"
    key = FIX / f"listening074-{stage}.json"
    cases, arms = groups(stage, key, json.loads(path.read_text()))
    if stage == "performance":
        final, usable = labels(session)
        if final.keys() != cases.keys():
            raise ValueError("Director fixture mismatch")
    result = []
    for (model, arm), items in arms.items():
        splits = defaultdict(dict)
        for k, r in items.items():
            if stage == "regression":
                bucket = (
                    "outliers"
                    if k.startswith("retake")
                    else ("emotion" if r["axis"] == "emotion" else "controls")
                )
            else:
                bucket = r["axis"]
            splits[bucket][k] = r
        gold = final if stage == "performance" else {k: r["expected"] for k, r in cases.items()}
        by_group = {name: stats(part, gold) for name, part in splits.items()}
        if stage == "performance":
            by_group["usability"] = stats(items, usable)
        result.append(
            dict(
                model=model,
                arm=arm,
                metrics=by_group,
                seconds=mean(r["seconds"] for r in items.values()),
                cost=sum(r["cost"] for r in items.values()),
            )
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("performance", "regression", "transfer"))
    args = parser.parse_args()
    session = (
        Session.model_validate_json(REVISION.read_bytes()) if args.stage == "performance" else None
    )
    print(json.dumps(score(args.stage, session), indent=2))
