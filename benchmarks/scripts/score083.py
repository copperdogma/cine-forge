"""Offline cue-position comparison. Blind emotion selection is diagnostic only."""

from collections import Counter
from itertools import product
from statistics import mean

import emotion083 as trial

REPORT = trial.REPORT
ROOT = trial.cast.ROOT
MEDIA = trial.MEDIA
JUDGES = trial.panel.listener.JUDGES
GROUPS = {"sarcastic": "broad", "irritated": "nuanced"}
DRIFT = {"accept": "drift", "reject": "stable", "unsure": "unsure"}
AXES = ("acting", "voice", "met", "integrity", "no_drift")


def verify_reviews(reviews):
    if tuple(r["model"] for r in reviews) != JUDGES:
        raise ValueError("Expected both independent listeners")
    for r in reviews:
        tones = r["tones"]
        if not tones or not tones.keys() <= trial.LABELS.keys():
            raise ValueError("Missing or unknown emotion")
        for label, intensity in tones.items():
            if label in {"flat", "unclear"}:
                if len(tones) != 1 or intensity is not None:
                    raise ValueError("Flat and unclear must be exclusive and have no intensity")
            elif intensity not in {"subtle", "moderate", "strong"}:
                raise ValueError("Invalid emotion intensity")
        if any(r[k] not in DRIFT for k in ("acting", "voice", "met", "integrity", "drift")):
            raise ValueError("Invalid listener decision")


def verify_recording(row, name):
    path = ROOT / row["file"]
    if path != MEDIA / f"{name}.wav" or not path.resolve().is_relative_to(MEDIA.resolve()):
        raise ValueError("Unexpected recording")
    if trial.panel.it.api.digest(path.read_bytes()) != row["sha256"]:
        raise ValueError("Media changed")


def verify_panel(data):
    calls, refs, cases = data["calls"], data["references"], data["cases"]
    if len(calls) != 64 or len({c["response_id"] for c in calls if c["response_id"]}) != 64:
        raise ValueError("Incomplete or duplicate receipts")
    anchors = {(r["model"], r["voice"]): r for r in refs}
    if len(refs) != len(trial.ROSTER) or anchors.keys() != set(trial.ROSTER):
        raise ValueError("Missing or duplicate reference")
    if data["labels"] != trial.LABELS:
        raise ValueError("Unexpected label vocabulary")
    design = Counter(product(trial.ROSTER, trial.SCENES, trial.ARMS))
    actual = Counter(((c["model"], c["voice"]), c["scene"], c["arm"]) for c in cases)
    if actual != design:
        raise ValueError("Unbalanced paired design")
    if len({r["sha256"] for r in refs + cases}) != len(refs + cases):
        raise ValueError("Duplicate audio")
    for i, preset in enumerate(trial.ROSTER):
        verify_recording(anchors[preset], trial.old.stem(i, "neutral"))
    for row in cases:
        preset = row["model"], row["voice"]
        ref = anchors[preset]
        if (row["reference"], row["reference_sha256"]) != (ref["file"], ref["sha256"]):
            raise ValueError("Mismatched reference")
        tone, context, direction, start, end = trial.SCENES[row["scene"]]
        if (row["tone"], row["group"], row["context"], row["direction"], row["line"]) != (
            tone,
            GROUPS[tone],
            context,
            direction,
            f"{start} {end}",
        ):
            raise ValueError("Changed script or direction")
        name = trial.old.stem(trial.ROSTER.index(preset), f"{row['arm']}-{row['scene']}")
        if row["id"] != name:
            raise ValueError("Wrong take ID")
        verify_recording(row, name)
        verify_reviews(row["reviews"])


def counts(rows):
    passed = Counter(dict.fromkeys((*AXES, "joint"), 0))
    uncertain = Counter()
    agreement = Counter()
    intensity = {judge: Counter() for judge in JUDGES}
    for row in rows:
        a, b = row["reviews"]
        successes = []
        for axis in AXES:
            field, target = ("drift", "reject") if axis == "no_drift" else (axis, "accept")
            successes.append(a[field] == b[field] == target)
            passed[axis] += int(successes[-1])
            agreement[axis] += int(a[field] == b[field])
            uncertain[axis] += sum(r[field] == "unsure" for r in (a, b))
        passed["joint"] += int(all(successes))
        for review in (a, b):
            tones = review["tones"]
            rating = "unclear" if "unclear" in tones else tones.get(row["tone"], "absent")
            intensity[review["model"]][rating] += 1
    return dict(
        n=len(rows),
        passed=dict(passed),
        agreement=dict(agreement),
        uncertain_votes=dict(uncertain),
        target_intensity=intensity,
        cost_usd=mean(r["generation"]["cost"] for r in rows),
        latency_ms=1000 * mean(r["generation"]["seconds"] for r in rows),
    )


def drift_transitions(rows):
    """Count front → middle within one listener, model, voice and script."""
    matched = {(r["model"], r["voice"], r["scene"], r["arm"]): r["reviews"] for r in rows}
    result = {j: {} for j in JUDGES}
    for index, judge in enumerate(JUDGES):
        for model, voice in trial.ROSTER:
            changes = Counter()
            for scene in trial.SCENES:
                states = [
                    DRIFT[matched[model, voice, scene, arm][index]["drift"]] for arm in trial.ARMS
                ]
                changes["→".join(states)] += 1
            result[judge].setdefault(model, {})[voice] = dict(changes)
    return result


def verify_assignments(data):
    import listen083 as runner

    calls = {(r["tag"], r["model"]): r for r in data["calls"]}
    if len(calls) != 64:
        raise ValueError("Missing judge response")
    rows = {r["id"]: r for r in data["cases"]}
    for idx, (i, keys) in enumerate(runner.schedule()):
        for letter, key in zip("AB", keys, strict=True):
            row = rows[trial.old.stem(i, key)]
            for m in JUDGES:
                parts = []
                for phase in ("blind", "guided"):
                    call = calls[f"pair{idx}-{phase}", m]
                    if call["order"] != keys or call["phase"] != phase:
                        raise ValueError("Wrong ordering")
                    parts.append(call[letter])
                if runner.merge(*parts, m) not in row["reviews"]:
                    raise ValueError("Wrong vote")


def summarize(data):
    verify_panel(data)
    groups = {}
    cases = data["cases"]
    for group in GROUPS.values():
        groups[group] = {}
        for model in dict.fromkeys(m for m, _ in trial.ROSTER):
            arms = groups[group][model] = {}
            for arm in trial.ARMS:
                arms[arm] = counts(
                    [r for r in cases if (r["group"], r["model"], r["arm"]) == (group, model, arm)]
                )
    return dict(
        groups=groups,
        drift_transitions=drift_transitions(cases),
        generation_usd=sum(r["generation"]["cost"] for r in cases + data["references"]),
        listening_usd=sum(c["cost"] for c in data["calls"]),
    )


if __name__ == "__main__":
    data = trial.panel.read(REPORT)
    verify_assignments(data)
    summary = summarize(data)
    trial.old.freeze(REPORT.with_name("emotion083-scores.json"), summary)
    print(summary)
