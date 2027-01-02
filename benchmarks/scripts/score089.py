"""Separate blind recognition from brief-aware quality checks. Never rank acting by guess."""

import re
from collections import Counter
from itertools import combinations

import audience089 as a
from score088 import prediction

RESULTS = a.e.RESULTS
AXES = ("words", "technical", "plausible")


def transcripts():
    doc = a.read(RESULTS / "transcripts089.json")
    if doc["models"] != ["ggml-base.en.bin", "ggml-small.en.bin"] or len(doc["clips"]) != 12:
        raise ValueError("Incomplete transcripts")
    return doc["clips"]


def word_match(text):
    return re.findall("[a-z]+", text.lower()) == re.findall("[a-z]+", a.LINE.lower())


def load_calls(rows):
    calls = {}
    ids = set()
    for arm, (_, schema) in a.RULES.items():
        for index, model in enumerate(a.prior.MODELS):
            batch = a.read(RESULTS / f"listen089-{arm}-{index}.json")
            for row, call in zip(rows, batch, strict=True):
                key = call["response_id"]
                if not key or key in ids or call["clip"] != row["sha256"] or call["model"] != model:
                    raise ValueError("Wrong response assignment")
                ids.add(key)
                parsed = schema.model_validate({k: call[k] for k in schema.model_fields})
                if not parsed.evidence.strip():
                    raise ValueError("Missing evidence")
                calls[row["sha256"], index, arm] = call
    return calls


def select(rows):
    # Every admissible set has three readings per emotion and at least two per audience.
    # Ties use frozen generation order, never recognition or interpretation.
    for group in combinations([r for r in rows if r["eligible"]], 9):
        if Counter(r["context"] for r in group) == dict.fromkeys(a.CONTEXTS, 3) and all(
            sum(r["target"] == k for r in group) >= 2 for k in a.e.PEOPLE
        ):
            return {r["id"] for r in group}
    raise ValueError("No balanced audition after dialogue and technical screening")


def evaluate(row, calls, texts):
    key = row["sha256"]
    judges = {}
    checks = {}
    if len(texts) != 2:
        raise ValueError("Missing transcript")
    for i, name in enumerate(("astra", "neon")):
        forced = calls[key, i, "forced"]
        prob = calls[key, i, "probability"]
        quality = calls[key, i, "quality"]
        top, p = prediction("probability", prob)
        if p is None:
            raise ValueError("Invalid distribution")
        judges[name] = dict(
            choice=forced["choice"],
            evidence=forced["evidence"],
            probabilities={k: prob[k] for k in p},
            top=top,
        )
        checks[name] = {k: quality[k] for k in (*AXES, "evidence")}
    matched = sum(map(word_match, texts))
    eligible = matched == 2 and all(
        c[k] == "accept" for c in checks.values() for k in ("words", "technical")
    )
    return dict(
        id=key,
        path=row["file"],
        target=row["target"],
        context=row["context"],
        judges=judges,
        checks=checks,
        transcript_matches=matched,
        eligible=eligible,
    )


def metrics(rows):
    if len(rows) != 12 or {(r["context"], r["target"]) for r in rows} != set(a.ORDER):
        raise ValueError("Missing or repeated conditions")
    result = {}
    for context in ("all", *a.CONTEXTS):
        part = [r for r in rows if context == "all" or r["context"] == context]
        group = dict(
            n=len(part),
            transcript_agreement=sum(r["transcript_matches"] == 2 for r in part),
            eligible=sum(r["eligible"] for r in part),
        )
        for name in ("astra", "neon"):
            item = {axis: dict(Counter(r["checks"][name][axis] for r in part)) for axis in AXES}
            for arm, k in (("forced", "choice"), ("probability", "top")):
                guesses = [r["judges"][name][k] for r in part]
                item[arm] = dict(
                    counts=dict(Counter(guesses)),
                    recovered=sum(r["target"] == v for r, v in zip(part, guesses, strict=True)),
                )
            item["target_mass"] = (
                sum(r["judges"][name]["probabilities"][r["target"]] for r in part) / 100 / len(part)
            )
            group[name] = item
        result[context] = group
    return result


def main():
    rows = a.sources()
    calls = load_calls(rows)
    texts = transcripts()
    cases = [evaluate(r, calls, texts[r["sha256"]]) for r in rows]
    selected = select(cases)
    for case in cases:
        case["selected"] = case["id"] in selected
    summary = metrics(cases)
    a.e.old.freeze(RESULTS / "listen089.json", cases)
    a.e.old.freeze(RESULTS / "score089.json", summary)
    print(summary)


if __name__ == "__main__":
    main()
