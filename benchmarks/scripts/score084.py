"""Offline 084 scoring. Keep range, direction and identity denominators separate."""

import argparse
from collections import Counter
from math import isfinite
from statistics import mean

import perform084 as trial

ROOT = trial.cast.ROOT
MEDIA = trial.MEDIA
REPORT = trial.REPORT
JUDGES = trial.panel.listener.JUDGES
KINDS = {"range": trial.RANGE, "direction": trial.SCENES, "continuity": ("same", "switch")}
DECISIONS = {"accept", "reject", "unsure"}


def verify_reviews(kind, reviews):
    if tuple(v["model"] for v in reviews) != JUDGES:
        raise ValueError("Expected both independent listeners")
    for vote in reviews:
        if not vote.get("evidence", "").strip():
            raise ValueError("Missing listener evidence")
        if kind != "range":
            if vote["decision"] not in DECISIONS:
                raise ValueError("Invalid decision")
            if kind == "direction" and vote["integrity"] not in DECISIONS:
                raise ValueError("Invalid integrity")
            continue
        tones = vote["tones"]
        if not tones or not tones.keys() <= trial.LABELS.keys():
            raise ValueError("Missing or unknown emotion")
        for label, level in tones.items():
            if label in ("flat", "unclear"):
                if len(tones) != 1 or level is not None:
                    raise ValueError("Flat or unclear is exclusive, without intensity")
            elif level not in ("subtle", "moderate", "strong"):
                raise ValueError("Invalid intensity")


def verify_recordings(recordings):
    expected = {trial.old.stem(i, k): (i, k) for i in range(len(trial.ROSTER)) for k in trial.KEYS}
    if recordings.keys() != expected.keys():
        raise ValueError("Incomplete recording set")
    if len({r["sha256"] for r in recordings.values()}) != len(expected):
        raise ValueError("Duplicate recording")
    for name, (i, key) in expected.items():
        r = recordings[name]
        if (r["model"], r["voice"]) != trial.ROSTER[i] or r["line"] != trial.script(i, key)[0]:
            raise ValueError("Recording script or preset mismatch")
        path = ROOT / r["file"]
        if path != MEDIA / (name + ".wav") or not path.resolve().is_relative_to(MEDIA.resolve()):
            raise ValueError("Unexpected recording path")
        if trial.panel.it.api.digest(path.read_bytes()) != r["sha256"]:
            raise ValueError("Media changed")
        if any(
            not isfinite(r["generation"][k]) or r["generation"][k] <= 0 for k in ("seconds", "cost")
        ):
            raise ValueError("Invalid synthesis cost or latency")


def verify_panel(data):
    if data["labels"] != trial.LABELS:
        raise ValueError("Changed vocabulary")
    calls = data["calls"]
    expected_calls = len(trial.ROSTER) * len(JUDGES) * (2 + len(trial.SCENES) // 3 + 2)
    if (
        len(calls) != expected_calls
        or len({c["response_id"] for c in calls if c["response_id"]}) != expected_calls
    ):
        raise ValueError("Incomplete or duplicate receipts")
    if any(not isfinite(c["cost"]) or c["cost"] <= 0 for c in calls):
        raise ValueError("Invalid listening cost")
    verify_recordings(data["recordings"])
    expected = Counter(
        (kind, i, k) for kind, keys in KINDS.items() for i in range(len(trial.ROSTER)) for k in keys
    )
    rows = data["cases"]
    if Counter((r["kind"], r["i"], r["key"]) for r in rows) != expected:
        raise ValueError("Unbalanced cases")
    if len({r["id"] for r in rows if r["id"]}) != len(rows):
        raise ValueError("Missing or duplicate case ID")
    for row in rows:
        i, k, kind = row["i"], row["key"], row["kind"]
        if kind == "continuity":
            ids = [
                trial.old.stem(i, "opening"),
                trial.old.stem(i if k == "same" else i ^ 1, "return"),
            ]
        else:
            ids = [trial.old.stem(i, k)]
        if row["clips"] != ids:
            raise ValueError("Mismatch in case assignment")
        verify_reviews(kind, row["reviews"])


def metrics(row, vote):
    key = row["key"]
    if row["kind"] == "range":
        tones = vote["tones"]
        exact = tones.get(key) == trial.RANGE[key][0]
        return dict(recognized=key in tones, intensity=exact, joint=exact)
    if row["kind"] == "direction":
        fit = vote["decision"] == "accept"
        intact = vote["integrity"] == "accept"
        return dict(fit=fit, integrity=intact, joint=fit and intact)
    correct = vote["decision"] == ("accept" if key == "same" else "reject")
    return dict(same=key == "same" and correct, switch=key == "switch" and correct, joint=correct)


def counts(rows, recordings):
    names = sorted({name for r in rows for name in r["clips"]})
    renders = [recordings[name]["generation"] for name in names]
    passed = Counter()
    judges = {m: Counter() for m in JUDGES}
    for row in rows:
        results = []
        for v in row["reviews"]:
            c = judges[v["model"]]
            outcome = metrics(row, v)
            results.append(outcome)
            for axis, ok in outcome.items():
                c[axis] += int(ok)
            if row["kind"] == "range":
                c["extra_labels"] += len(set(v["tones"]) - {"flat", "unclear", row["key"]})
                c["unclear"] += int("unclear" in v["tones"])
                c["flat"] += int("flat" in v["tones"])
            else:
                c["unsure"] += int(v["decision"] == "unsure")
                if row["kind"] == "direction":
                    c["integrity_unsure"] += int(v["integrity"] == "unsure")
        for axis in results[0]:
            passed[axis] += int(all(r[axis] for r in results))
    return dict(
        n=len(rows),
        passed=passed,
        judges=judges,
        syntheses=len(names),
        cost_usd=mean(g["cost"] for g in renders),
        latency_ms=1000 * mean(g["seconds"] for g in renders),
    )


def summarize(data):
    verify_panel(data)
    records = data["recordings"]
    groups = {}
    for kind in KINDS:
        groups[kind] = {}
        for model in dict.fromkeys(m for m, _ in trial.ROSTER):
            rows = [
                r for r in data["cases"] if r["kind"] == kind and trial.ROSTER[r["i"]][0] == model
            ]
            groups[kind][model] = counts(rows, records)
    return dict(
        groups=groups,
        generation_usd=sum(r["generation"]["cost"] for r in records.values()),
        listening_usd=sum(c["cost"] for c in data["calls"]),
    )


if __name__ == "__main__":
    from listen084 import assemble

    cli = argparse.ArgumentParser()
    cli.add_argument("--task", choices=tuple(KINDS))
    args = cli.parse_args()
    data = trial.panel.read(REPORT)
    if assemble(data["calls"]) != data["cases"]:
        raise ValueError("Detached reviews")
    summary = summarize(data)
    trial.old.freeze(REPORT.with_name("perform084-scores.json"), summary)
    print(summary["groups"][args.task] if args.task else summary)
