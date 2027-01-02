"""Offline paired comparison of generation and listening prompts on the same performances."""

from collections import Counter
from itertools import product

import emotion082 as trial
import score081

panel = score081.panel
ROOT = panel.e.cast.ROOT
REPORT = trial.REPORT
VOICES = {model: tuple((panel.e.cast.DIRECT | panel.e.cast.OR)[model]) for model in panel.e.ENGINES}
GROUPS = {"broad": ("terrified", "sarcastic"), "nuanced": ("irritated",)}
ARMS = ("short", "rich")
JUDGING = {"baseline": "baseline_reviews", "revised": "reviews"}


def verify_panel(data):
    cases, refs, calls = data["cases"], data["references"], data["calls"]
    if len(calls) != 72 or len({c["response_id"] for c in calls if c["response_id"]}) != 72:
        raise ValueError("Incomplete or duplicate listener receipts")
    anchors = {(r["model"], r["voice"]): (r["file"], r["sha256"]) for r in refs}
    expected = {(m, v) for m, voices in VOICES.items() for v in voices}
    if anchors.keys() != expected or len(refs) != len(expected):
        raise ValueError("Expected one reference per model and voice")
    design = Counter(
        (m, v, arm, group, tone)
        for (m, v), arm, (group, tones) in product(expected, ARMS, GROUPS.items())
        for tone in tones
    )
    actual = Counter((c["model"], c["voice"], c["arm"], c["group"], c["tone"]) for c in cases)
    if actual != design or len({c["id"] for c in cases}) != len(cases):
        raise ValueError("Unbalanced case matrix")
    for c in cases:
        if anchors[c["model"], c["voice"]] != (c["reference"], c["reference_sha256"]):
            raise ValueError("Mismatched reference")
        i = trial.ROSTER.index((c["model"], c["voice"]))
        key = f"{c['arm']}-{c['tone']}"
        if c["line"] != " ".join(trial.script(i, key)):
            raise ValueError("Changed script rotation")
        if (c["context"], c["direction"]) != trial.NOTES[c["tone"]][:2]:
            raise ValueError("Changed direction")
    recordings = cases + refs
    if len({r["sha256"] for r in recordings}) != len(recordings):
        raise ValueError("Duplicate recordings")
    for r in recordings:
        path = (ROOT / r["file"]).resolve()
        if not path.is_relative_to(ROOT.resolve()) or path.suffix != ".wav":
            raise ValueError("Unexpected media path")
        if panel.it.api.digest(path.read_bytes()) != r["sha256"]:
            raise ValueError("Media changed")


def verify_assignments(data):
    """Reconcile aggregate votes with the separate A/B/C calls for each judge."""
    import listen082

    calls = {(c["tag"], c["model"]): c for c in data["calls"]}
    rows = {r["id"]: r for r in data["cases"]}
    if len(calls) != 72 or data["labels"] != trial.LABELS:
        raise ValueError("Incomplete listening design")
    for i, j, keys in listen082.schedule():
        for letter, key in zip(panel.KEYS, keys, strict=True):
            r = rows[trial.old.stem(i, key)]
            if (r["model"], r["voice"]) != trial.ROSTER[i] or key != r["arm"] + "-" + r["tone"]:
                raise ValueError("Voice or arm mismatch")
            if ROOT / r["file"] != trial.MEDIA / (r["id"] + ".wav"):
                raise ValueError("Wrong take")
            for m in panel.listener.JUDGES:
                parts = {}
                for phase in ("blind", *JUDGING):
                    call = calls[f"panel{i}-{j}-{phase}", m]
                    if call["order"] != keys or call["phase"] != phase:
                        raise ValueError("Wrong call order")
                    parts[phase] = call[letter]
                for phase, field in JUDGING.items():
                    vote = dict(model=m, **parts["blind"], **parts[phase])
                    if vote not in r[field]:
                        raise ValueError("Mismatched vote")


def summarize(data):
    verify_panel(data)
    groups = {}
    for group in GROUPS:
        groups[group] = {}
        for model in VOICES:
            arms = groups[group][model] = {}
            for arm in ARMS:
                rows = [
                    r
                    for r in data["cases"]
                    if (r["group"], r["model"], r["arm"]) == (group, model, arm)
                ]
                arms[arm] = {
                    name: score081.counts([dict(r, reviews=r[field]) for r in rows])
                    for name, field in JUDGING.items()
                }
    return dict(
        groups=groups,
        generation_usd=sum(r["generation"]["cost"] for r in data["cases"] + data["references"]),
        listening_usd=sum(c["cost"] for c in data["calls"]),
    )


if __name__ == "__main__":
    report = panel.read(REPORT)
    verify_assignments(report)
    summary = summarize(report)
    panel.e.freeze(REPORT.with_name("emotion082-scores.json"), summary)
    print(summary)
