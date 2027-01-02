"""Offline strict joint and per-axis counts. Keep assigned controls and director flags separate."""

from collections import Counter
from statistics import mean

import listen081 as panel

e = panel.e
AXES = ("tone", "acting", "voice", "met", "integrity")
FLAGS = [
    ("microsoft/mai-voice-2.1", 1),
    ("bytedance-seed/seed-tts-3-0", 1),
    ("gemini-3.8-flash-tts", 0),
    ("qwen/qwen-audio-3.1-tts-plus", 0),
    ("fish-audio/drama-3", 0),
    ("grok", 1),
]


def counts(rows):
    scores = Counter(dict.fromkeys((*AXES, "strict"), 0))
    agreement = Counter()
    unclear = Counter()
    for row in rows:
        a, b = row["reviews"]
        if (a["model"], b["model"]) != panel.listener.JUDGES:
            raise ValueError("Two independent listeners required")
        passed = []
        for axis in AXES:
            target = row["tone"] if axis == "tone" else "accept"
            passed.append(a[axis] == b[axis] == target)
            scores[axis] += int(passed[-1])
            agreement[axis] += int(a[axis] == b[axis])
            unclear[axis] += sum(r[axis] in ("unclear", "unsure") for r in (a, b))
        scores["strict"] += int(all(passed))
    return dict(
        n=len(rows),
        passed=dict(scores),
        agreement=dict(agreement),
        uncertain_votes=dict(unclear),
        cost_usd=mean(r["generation"]["cost"] for r in rows),
        latency_ms=1000 * mean(r["generation"]["seconds"] for r in rows),
    )


def votes(rows, axis):
    return {
        m: dict(Counter(r[axis] for c in rows for r in c["reviews"] if r["model"] == m))
        for m in panel.listener.JUDGES
    }


def verify_panel(d):
    if d["labels"] != e.LABELS or len(d["controls"]) != 12 or len(d["references"]) != 3:
        raise ValueError("Unbalanced panel")
    calls = {(r["tag"], r["model"]): r for r in d["calls"]}
    if len({r["response_id"] for r in calls.values() if r["response_id"]}) != 54:
        raise ValueError("Listener provenance")
    for i, (model, voice) in enumerate(e.ENGINES.items()):
        blind, guided = {}, {}
        for phase, groups in panel.schedule().items():
            for j, g in enumerate(groups):
                for m in panel.listener.JUDGES:
                    r = calls[f"listen{i}-{phase}-{j}", m]
                    if r["order"] != [list(pair) for pair in g] or r["phase"] != phase:
                        raise ValueError("Changed listening order")
                    for key, (k, target) in zip(panel.KEYS, g, strict=True):
                        if phase == "blind":
                            blind[k, m] = r[key]
                        else:
                            guided[k, target, m] = r[key]
        (ref,) = [r for r in d["references"] if r["model"] == model]
        if (
            ref["voice"] != voice
            or e.MEDIA / (e.stem(i, "neutral") + ".wav") != e.cast.ROOT / ref["file"]
        ):
            raise ValueError("Reference changed")
        probes = [r for r in d["controls"] if r["model"] == model]
        if Counter((r["tone"], r["target"]) for r in probes) != Counter(panel.WRONG.items()):
            raise ValueError("Control changed")
        for r in probes + [c for c in d["cases"] if c["model"] == model]:
            k = r["tone"]
            if "target" not in r and (
                r["voice"] != voice
                or r["line"] != e.LINE
                or r["reference_sha256"] != ref["sha256"]
                or (r["context"], r["direction"]) != e.NOTES[k][1:3]
            ):
                raise ValueError("Brief changed")
            expected = [
                dict(model=m, **blind[k, m], **guided[k, r.get("target", k), m])
                for m in panel.listener.JUDGES
            ]
            if r["reviews"] != expected or panel.wavefile(i, k) != e.cast.ROOT / r["file"]:
                raise ValueError("Review misalignment")


def summarize(d):
    verify_panel(d)
    cases, controls = d["cases"], d["controls"]
    unique = cases + d["references"] + [c for c in controls if c["tone"] == "flat"]
    if len(unique) != 39 or len({c["sha256"] for c in unique}) != 39 or len(d["calls"]) != 54:
        raise ValueError("Incomplete panel or duplicate audio")
    for c in unique + controls:
        if panel.it.api.digest((e.cast.ROOT / c["file"]).read_bytes()) != c["sha256"]:
            raise ValueError("Media changed")
    groups = {}
    for name, tones in (("broad", e.TONES[:8]), ("nuanced", e.TONES[8:])):
        groups[name] = {}
        for model in e.ENGINES:
            rows = [c for c in cases if c["model"] == model and c["group"] == name]
            if Counter(c["tone"] for c in rows) != Counter(tones):
                raise ValueError("Unbalanced direction panel")
            groups[name][model] = counts(rows)
    old = panel.read(e.REPORT.with_name("continuity079.json"))["scores"]
    flags = [old[m]["roles"][i] for m, i in FLAGS]
    return dict(
        groups=groups,
        historical_flat_acting=votes(flags, "acting"),
        assigned_flat_direction=votes([c for c in controls if c["tone"] == "flat"], "met"),
        swapped_direction=votes([c for c in controls if c["tone"] != "flat"], "met"),
        generation_usd=sum(c["generation"]["cost"] for c in unique),
        listening_usd=sum(c["cost"] for c in d["calls"]),
    )


if __name__ == "__main__":
    summary = summarize(panel.read(e.REPORT))
    e.freeze(e.REPORT.with_name("emotion081-scores.json"), summary)
    print(summary)
