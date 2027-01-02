"""Replay both listener receipts against the exact audio, summarize costs and outcomes."""

import json
from collections import Counter
from statistics import mean
from unittest.mock import patch

import cast079 as cast
import iteration076 as it
import listen079 as listen
import routes079 as routes

RESULT = cast.ROOT / "benchmarks/results/continuity079.json"
AXES = ("voice", "personality", "fit", "continuity", "acting", "integrity", "ready")


def read(path):
    return json.loads(path.read_text())


def source(model, role, j, path):
    receipt = cast.OUT / path.with_suffix(".json").name
    d = read(receipt)
    raw = cast.OUT / path.name
    line, beat = cast.BEATS[j]
    if (d["arm"], d["voice"], d["line"], d["direction"]) != (
        model,
        listen.CANDIDATES[model][role],
        line,
        f"{cast.ROLES[role]} {beat}",
    ) or it.api.digest(raw.read_bytes()) != d["sha"]:
        raise ValueError("Wrong source")
    meta = d["meta"]
    billing = None
    if model in routes.SLUGS:
        billing = read(cast.OUT / "billing" / receipt.name)
        if (
            billing["id"] != meta["response_id"]
            or not billing["model"].startswith(model)
            or billing["total_cost"] > d["reserved"]
        ):
            raise ValueError("Unverified billing record")
    cost = billing["total_cost"] if billing else d["exposure"]
    if not 0 < cost <= d["reserved"]:
        raise ValueError("Billing mismatch")
    return dict(
        file=path.name,
        sha256=it.api.digest(path.read_bytes()),
        source_sha256=d["sha"],
        receipt=it.api.digest(receipt.read_bytes()),
        model=meta["model"],
        voice=d["voice"],
        usage=meta["usage"],
        response_id=meta["response_id"],
        billing=billing,
        cost=cost,
        seconds=d["seconds"],
    )


def case(model, role):
    files = listen.clips(model, role)
    calls = [source(model, role, j, f) for j, f in enumerate(files)]
    reviews = listen.review(cast.name(model, role, "arc"), files, False)
    return dict(
        calls=calls,
        reviews=reviews,
        exact_repeat=calls[0]["sha256"] == calls[-1]["sha256"],
        decision=listen.decision(reviews, role),
    )


def summary(cases):
    if len(cases) != 2:
        raise ValueError("Both characters required")
    calls = [c for row in cases for c in row["calls"]]
    reviews = [r for row in cases for r in row["reviews"]]
    return dict(
        passes={k: sum(row["decision"][k] for row in cases) for k in AXES},
        cost_usd=mean(c["cost"] for c in calls),
        latency_ms=mean(c["seconds"] for c in calls) * 1000,
        generation_total=sum(c["cost"] for c in calls),
        judging_total=sum(r["cost"] for r in reviews),
        exact_repeats=sum(row["exact_repeat"] for row in cases),
        roles=cases,
    )


def report():
    anchors = listen.clips(cast.GOOGLE, 0)
    controls = {
        "repeat": listen.review("repeat", anchors[:1] * 4, False),
        "swap": listen.review("swap", anchors[:1] * 3 + listen.clips(cast.GOOGLE, 1)[:1], False),
    }
    controls_ok = all(
        r["voice"] == ("accept" if tag == "repeat" else "reject")
        for tag, rs in controls.items()
        for r in rs
    )
    scores = {}
    held = {}
    for model in listen.CANDIDATES:
        files = [f for role in range(2) for f in listen.clips(model, role)]
        if not all(f.exists() for f in files):
            held[model] = dict(completed=sum(f.exists() for f in files))
            continue
        scores[model] = summary([case(model, role) for role in range(2)])
        print(model, *scores[model]["passes"].values())
    receipts = [read(p) for p in sorted(cast.OUT.glob("*.json"))]
    ids = [r["meta"]["response_id"] for r in receipts if r.get("meta", {}).get("response_id")]
    ids.extend(
        r["response_id"] for s in scores.values() for row in s["roles"] for r in row["reviews"]
    )
    if len(set(ids)) != len(ids):
        raise ValueError("Reused response")
    costs = Counter()
    for r in receipts:
        if "meta" in r:
            if r["arm"] not in routes.SLUGS:
                costs["generation"] += r["exposure"]
        elif "verdict" in r:
            costs["listeners"] += r["exposure"]
        else:
            costs["unknown_reservation"] += r["exposure"]
    costs["generation"] += sum(
        read(p)["total_cost"] for p in sorted((cast.OUT / "billing").glob("*.json"))
    )
    if sum(costs.values()) > 5:
        raise ValueError("Budget")
    contracts = {
        f.name: it.api.digest(f.read_bytes())
        for f in [cast.RULES, routes.CONTRACT, cast.FIX / "listen079.json"]
    }
    return dict(
        contracts=contracts,
        controls=controls,
        controls_ok=controls_ok,
        calls=len(receipts),
        costs=costs,
        scores=scores,
        held=held,
    )


if __name__ == "__main__":
    with patch.object(it.api, "OUT", cast.OUT), patch.object(it, "OUT", cast.OUT):
        data = report()
    body = json.dumps(data, indent=2) + "\n"
    if not RESULT.exists():
        with RESULT.open("x") as out:
            out.write(body)
    if body != RESULT.read_text():
        raise ValueError("Report drift")
