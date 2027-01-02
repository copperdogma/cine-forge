"""Paired agreement with a blind director, distinct from recovery of the acting brief."""

from statistics import mean

import listen088 as e
from score086 import read


def prediction(arm, call):
    schema = e.RULES[arm][1]
    answer = schema.model_validate({k: call[k] for k in schema.model_fields})
    if not answer.evidence.strip():
        raise ValueError("Empty evidence")
    if arm != "probability":
        return answer.choice, None
    p = {k: call[k] / 100 for k in e.LABELS}
    if sum(call[k] for k in e.LABELS) != 100:
        return "invalid", None
    top = [k for k in p if p[k] == max(p.values())]
    return top[0] if len(top) == 1 else "tie", p


def brier(p, reference):
    return sum((p[k] - int(k == reference)) ** 2 for k in e.LABELS)


def summarize(arm, calls, rows, human):
    pairs = []
    for call, row in zip(calls, rows, strict=True):
        if call["clip"] != row["id"] or human[row["id"]] not in e.LABELS:
            raise ValueError("Unpaired observation")
        choice, p = prediction(arm, call)
        pairs.append(
            dict(
                clip=row["id"],
                director=human[row["id"]],
                target=row["target"],
                choice=choice,
                distribution=p,
            )
        )
    summary = dict(
        n=len(pairs),
        decisive=sum(x["choice"] in e.LABELS for x in pairs),
        unsure=sum(x["choice"] == "unsure" for x in pairs),
        ties=sum(x["choice"] == "tie" for x in pairs),
        invalid=sum(x["choice"] == "invalid" for x in pairs),
        latency_ms=round(mean(c["seconds"] for c in calls) * 1000, 3),
        cost_usd=round(mean(c["cost"] for c in calls), 9),
    )
    for ref in ("director", "target"):
        summary[ref] = sum(x["choice"] == x[ref] for x in pairs)
        if arm == "probability" and not summary["invalid"]:
            summary[ref + "_mass"] = mean(x["distribution"][x[ref]] for x in pairs)
            summary[ref + "_brier"] = mean(brier(x["distribution"], x[ref]) for x in pairs)
    return dict(summary=summary, cases=pairs)


def compare():
    rows, human = e.inputs()
    if read(e.FIX) != e.contract(rows):
        raise ValueError("Fixture drift")
    original = read(e.prev.RESULTS / "perform087.json")["calls"]
    seen = {c["response_id"] for c in original}
    hashes = {c["request_hash"] for c in original}
    results = {}
    for arm in e.RULES:
        calls = read(e.prev.RESULTS / f"listen088-{arm}.json")
        for c in calls:
            if not c["response_id"] or c["response_id"] in seen:
                raise ValueError("Missing or reused response")
            if arm == "original" and c["request_hash"] not in hashes:
                raise ValueError("Original prompt drift")
            seen.add(c["response_id"])
        results[arm] = {}
        for i, m in enumerate(e.MODELS):
            batch = calls[i::2]
            if any(c["model"] != m for c in batch):
                raise ValueError("Wrong judge")
            results[arm][m] = summarize(arm, batch, rows, human)
    return results


if __name__ == "__main__":
    results = compare()
    e.prev.old.freeze(e.prev.RESULTS / "score088.json", results)
    for arm, judges in results.items():
        for model, value in judges.items():
            print(arm, model, value["summary"])
