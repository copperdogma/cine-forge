"""Offline gate checks and provenance for the two blocked DeepSeek requests."""

import json
from decimal import Decimal

from run_glm54_cineforge_screen import ROOT, dump, snapshot


def read(path):
    return json.loads(path.read_text())


def verify():
    assert __debug__
    evidence = ROOT / "docs/evals/evidence/scout-129-upstream1214"
    protected = ROOT / "output/evals/scout-129-upstream1214"
    prior = ROOT / "output/evals/scout-129-deepseek1214"
    opening = evidence / "opening"
    route = read(opening / "route.json")
    assert route["key_http"] == 200
    assert route["public"]["tag"] == "deepseek"
    assert "deepseek" not in route["authenticated_providers"]
    matrix = read(opening / "matrix.json")
    assert matrix["provider"] == "DeepSeek"
    for row in matrix["controls"].values():
        assert snapshot(ROOT / row["request"]["path"]) == row["request"]
    for lane in ("script", "frames"):
        plan = read(opening / f"{lane}-freeze.json")
        for item in plan["files"] + [plan["request"]]:
            assert snapshot(ROOT / item["path"]) == item
        wire = read(protected / "opening" / f"{lane}-request.json")
        original = read(prior / "opening" / f"{lane}-request.json")
        policy = wire["body"].pop("provider")
        original["body"].pop("provider")
        assert wire == original
        assert wire["body"]["model"] == "deepseek/deepseek-v4.1-flash-1214"
        assert wire["body"]["response_format"]["json_schema"]["strict"]
        assert policy == dict(
            allow_fallbacks=False,
            data_collection="allow",
            max_price=dict(prompt=0.3, completion=1.2),
            only=["deepseek"],
            order=["deepseek"],
            require_parameters=True,
            zdr=False,
        )
        transport = read(opening / f"{lane}-transport.json")
        receipt = protected / "opening" / f"{lane}-raw.json"
        assert snapshot(receipt) == transport["receipt"]
        raw = read(receipt)
        assert not {"id", "usage", "choices", "model"} & set(raw)
        assert transport["http_status"] == raw["error"]["code"] == 404
        assert transport["provider_error"] == raw["error"]
        meta = raw["error"]["metadata"]
        assert meta["input_endpoint_count"] == 1
        assert meta["failed_routing_step"] == "Filter by Guardrails"
        (reason,) = meta["ineligibility_reasons"]
        assert reason["reason"] == "paid-model-training-violation-by-account"
        wallet = read(opening / f"{lane}-ledger.json")
        assert wallet["state"] == "rejected-before-inference"
        assert Decimal(wallet["reserved_usd"]) == Decimal("0.36765696")
        assert Decimal(wallet["settled_usd"]) == Decimal(wallet["unknown_usd"]) == 0
    dump(
        evidence / "manifest.json",
        dict(
            base="f1a5b5a1752d85ce216221be1d75253876017c41",
            actual_usd=0,
            unknown_usd=0,
            cap_usd=10,
            outcome="OpenRouter account disallowed upstream paid model training",
            raw_custody="Ignored owner synthetic inputs and protected router receipts.",
            reproduction="docs/evals/attempts/068-upstream1214-cineforge.md",
            evidence=[snapshot(p) for p in sorted(opening.glob("*.json"))],
            raw=[snapshot(p) for p in sorted(protected.rglob("*.json"))],
            scripts=[
                snapshot(p) for p in sorted((ROOT / "benchmarks/scripts").glob("*upstream1214.py"))
            ],
        ),
    )
    print("Two verified account policy rejections. No spend or outstanding reservations.")


if __name__ == "__main__":
    verify()
