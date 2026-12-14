"""Reconcile Attempt 067 without replaying any provider calls."""

import json
from decimal import Decimal

from run_glm54_cineforge_screen import ROOT, dump, snapshot

BASE = ROOT / "docs/evals/evidence/scout-129-deepseek1214"
OUT = ROOT / "output/evals/scout-129-deepseek1214"
SLUG = "deepseek/deepseek-v4.1-flash-1214"


def read(path):
    return json.loads(path.read_text())


def verify_producer(item):
    path = ROOT / item["path"]
    archived = BASE / (path.name + ".txt")
    if archived.exists():
        assert snapshot(archived) == dict(item, path=str(archived.relative_to(ROOT)))
    else:
        assert snapshot(path) == item


def verify():
    assert __debug__
    totals = {}
    for lane, limit in [("frames", Decimal("8.50")), ("script", Decimal("1.50"))]:
        spent = Decimal(0)
        held = Decimal(0)
        for run in ("opening", "recovery"):
            evidence = BASE / run
            freeze = read(evidence / f"{lane}-freeze.json")
            for item in freeze["files"] + [freeze["request"]]:
                verify_producer(item)
            wire = read(OUT / run / f"{lane}-request.json")
            assert wire == read(OUT / "opening" / f"{lane}-request.json")
            assert wire["url"] == "https://openrouter.ai/api/v1/chat/completions"
            body = wire["body"]
            assert body["model"] == SLUG and "models" not in body
            assert body["reasoning"]["effort"] == ("high" if lane == "frames" else "low")
            assert body["max_tokens"] == 16384
            assert body["response_format"]["json_schema"]["strict"]
            prefs = body["provider"]
            assert prefs["require_parameters"] and prefs["zdr"] and not prefs["allow_fallbacks"]
            assert prefs["only"] == ["cloudflare"] and prefs["data_collection"] == "deny"
            transport = read(evidence / f"{lane}-transport.json")
            raw_path = OUT / run / f"{lane}-raw.json"
            assert snapshot(raw_path) == transport["receipt"]
            raw = read(raw_path)
            wallet = evidence / f"{lane}-ledger.json"
            row = read(wallet)
            assert spent + held + Decimal(row["reserved_usd"]) <= limit
            if transport["http_status"] == 429:
                assert not {"id", "choices", "usage", "model"} & set(raw)
                error = raw["error"]
                assert error == transport["provider_error"] and error["code"] == 429
                assert error["metadata"]["limit_source"] == "upstream_provider_shared_pool"
                assert error["metadata"]["provider_name"] == "Cloudflare"
                assert SLUG in error["metadata"]["raw"]
                assert Decimal(row["settled_usd"]) == 0
                row.update(state="rejected-before-inference", unknown_usd="0")
                dump(wallet, row)
            else:
                assert transport["http_status"] == 200 and row["state"] == "settled"
            spent += Decimal(row["settled_usd"])
            held += Decimal(row["unknown_usd"])
            if run == "recovery":
                retry = read(evidence / f"{lane}-recovery.json")
                verify_producer(retry["driver"])
                assert retry["previous_raw_age_seconds"] >= 75
            review = evidence / f"{lane}-review-ledger.json"
            if review.exists():
                for entry in read(review).values():
                    spent += Decimal(entry["settled_usd"])
                    held += Decimal(entry["unknown_usd"])
            assert spent + held <= limit
        totals[lane] = dict(spent=str(spent), held=str(held), limit=str(limit))
    print(totals)
    dump(
        BASE / "manifest.json",
        dict(
            base="f1a5b5a1752d85ce216221be1d75253876017c41",
            totals=totals,
            raw_custody="Ignored owner directory with synthetic sources and protected receipts.",
            reproduction="docs/evals/attempts/067-deepseek1214-cineforge.md",
            frozen_producers=[snapshot(p) for p in sorted(BASE.glob("*.py.txt"))],
            raw=[snapshot(p) for p in sorted(OUT.rglob("*.json"))],
            producers=[
                snapshot(p) for p in sorted((ROOT / "benchmarks/scripts").glob("*scout129*.py"))
            ],
            evidence=[snapshot(p) for p in sorted(BASE.glob("*/*.json"))],
        ),
    )


if __name__ == "__main__":
    verify()
