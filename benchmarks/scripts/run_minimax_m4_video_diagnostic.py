#!/usr/bin/env python3
"""Scout 125 one-case, guarded M4 JSON-object ordered-frame diagnostic."""
from __future__ import annotations

import argparse
import base64
import fcntl
import hashlib
import json
import time
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import httpx
import review_glm54_cineforge_screen as review
import run_glm54_cineforge_screen as screen

if not __debug__:
    raise RuntimeError("Run without Python optimization so the spend guard stays active")

ROOT = screen.ROOT
OUT = ROOT / "output/evals/scout-125-minimax-m4"
EVIDENCE = ROOT / "docs/evals/evidence/scout-125-minimax-m4"
MODEL = "minimax/minimax-m4-20261203"
ALIAS = "minimax/minimax-m4"
CAP = Decimal("3.50")
FEE = Decimal("1.08")
M4_RESERVE = (1_000_000 * Decimal(".0000008") + 8192 * Decimal(".0000031")) * FEE
RESERVES = {
    "m4": M4_RESERVE,
    "m4-recovery": M4_RESERVE,
    "sol": Decimal(".09096"),
    "luna": Decimal(".0032"),
    "review-01": Decimal(".3048"),
    "review-02": Decimal(".3048"),
    "review-03": Decimal(".3048"),
    "review-repair": Decimal(".3048"),
}
LEDGER = EVIDENCE / "ledger.json"
FREEZE = EVIDENCE / "preflight.json"
dump = screen.dump
read = review.read
previous = review.previous
video = screen.video


def frame_case():
    _, _, _, cases = previous.configured()
    return next(case for case in cases if case["vars"]["evaluation_id"] == "vfp_active_001")


def candidate_wire(case):
    baseline = previous.request_for("sol", case)
    packet = baseline["packet"]
    payload = video._build_openai_payload(
        model=MODEL, user_text=baseline["user_text"], frames=packet["frames"], max_tokens=8192,
    )
    schema = video._to_openai_strict_schema(video.VideoAnalysisPrediction.model_json_schema())
    assert len(schema["properties"]) == 13
    content = payload["messages"][0]["content"]
    content.append({"type": "text", "text": "Return a JSON object matching this complete schema.\n"
                    + json.dumps(schema, sort_keys=True, separators=(",", ":"))})
    image_payloads = [
        part["image_url"]["url"].split(",", 1)[1]
        for part in content if part["type"] == "image_url"
    ]
    observed = [hashlib.sha256(base64.b64decode(data)).hexdigest() for data in image_payloads]
    assert observed == packet["frame_sha256"] and len(observed) == 5
    assert case["vars"]["clip_id"] not in baseline["user_text"]
    payload["max_tokens"] = payload.pop("max_completion_tokens")
    payload["reasoning"] = {"effort": "high"}
    payload["provider"] = {
        "order": ["minimax"], "only": ["minimax"], "allow_fallbacks": False,
        "require_parameters": True, "max_price": {"prompt": .8, "completion": 3.1},
    }
    return {"url": video.OPENROUTER_CHAT_URL, "payload": payload}


def check_route():
    endpoints = screen.get(f"/models/{MODEL}/endpoints", authenticated=True)["endpoints"]
    route = next(r for r in endpoints if r["name"] == f"Minimax | {MODEL}")
    assert route["tag"] == "minimax" and route["context_length"] == 1_000_000
    assert {"reasoning", "response_format"} <= set(route["supported_parameters"])
    assert "structured_outputs" not in route["supported_parameters"]
    assert Decimal(route["pricing"]["prompt"]) == Decimal(".0000008")
    assert Decimal(route["pricing"]["completion"]) == Decimal(".0000031")
    assert int(route["max_completion_tokens"]) >= 8192
    zdr = screen.get("/endpoints/zdr")
    with httpx.Client(timeout=20) as client:
        account = client.get(screen.ROUTER + "/key", headers=screen.auth())
        account.raise_for_status()
    dump(EVIDENCE / "route.json", {"endpoint": route, "owner_key_check_http": account.status_code,
         "public_zdr_listed": any(MODEL in str(row) or ALIAS in str(row) for row in zdr)})


def preflight():
    assert not LEDGER.exists(), "Existing ledger, use the original freeze"
    case = frame_case()
    wires = {"m4": candidate_wire(case)}
    request = previous.request_for("sol", case)
    for arm in ("sol", "luna"):
        wires[arm] = previous.render(arm, case)
    # Rendering captures without provider calls. Count requests are separate and non-generative.
    for name, wire in wires.items():
        dump(OUT / f"frozen-{name}-request.json", wire)
    source_files = [ROOT / path for path in screen.FROZEN["frames"]]
    source_files.extend(item["path"] for item in request["packet"]["frames"])
    source_files.extend([
        ROOT / "benchmarks/video_understanding_truth_v4/manifest.json",
        ROOT / "benchmarks/video_understanding_truth_v4/dialogue_confession_push_in/target.md",
        ROOT / "benchmarks/providers/video_understanding_provider.py",
        ROOT / "benchmarks/providers/video_understanding_transport.py",
        ROOT / "benchmarks/providers/video_understanding_provider_vision.py",
        ROOT / "benchmarks/providers/video_understanding_provider_support.py",
        Path(__file__), Path(review.__file__), Path(previous.__file__),
        Path(previous.maintained.__file__),
    ])
    assert sum(RESERVES.values()) < CAP
    dump(FREEZE, {
        "case": case["vars"]["evaluation_id"], "base": "56b4fcb9c0cb3ca80f8b07712eeff86f87ab275c",
        "frozen": [screen.snapshot(path) for path in source_files],
        "wires": {name: screen.snapshot(OUT / f"frozen-{name}-request.json") for name in wires},
        "scope": "one authored synthetic case, five JPEGs, no audio, no response cache",
        "configuration": {"m4": "high/8192, JSON object with full schema instructions",
                          "sol": "6.1 low/4096 strict Responses",
                          "luna": "6 low/1400 strict Responses",
                          "review": "fixed blind Claude Opus 4.6; five JPEGs, max 8192"},
        "caps_usd": {name: str(value) for name, value in RESERVES.items()},
        "all_slots_usd": str(sum(RESERVES.values())), "total_usd": str(CAP),
        "qualification": {"structure": .70, "rubric": .80, "combined": .80, "seconds": 15,
                          "per_call_usd": .02, "source": "growth, teal, zero invented events"},
    })


def physical(lane, name, wire, headers):
    del lane
    assert name in RESERVES
    ledger = read(LEDGER) if LEDGER.exists() else {}
    if name in ledger:
        row = ledger[name]
        assert read(OUT / f"{name}-request.json") == wire
        assert (OUT / f"{name}-raw.json").is_file(), f"Unresolved request for {name}; no replay"
        return read(OUT / f"{name}-raw.json"), row, lambda: dump(LEDGER, ledger)
    accounted = sum(
        Decimal(row["settled_usd"]) + Decimal(row["unknown_usd"])
        for row in ledger.values()
    )
    reserve = RESERVES[name]
    assert accounted + reserve <= CAP, "Owner cap blocks the next reservation"
    row = {"reserved_usd": str(reserve), "unknown_usd": str(reserve), "settled_usd": "0"}
    ledger[name] = row
    dump(OUT / f"{name}-request.json", wire)
    dump(LEDGER, ledger)
    started = time.monotonic()
    try:
        response = httpx.post(wire["url"], headers=headers, json=wire["payload"], timeout=120)
    except httpx.TransportError as exc:
        row.update(seconds=round(time.monotonic() - started, 3), failure=type(exc).__name__)
        dump(LEDGER, ledger)
        raise
    row.update(seconds=round(time.monotonic() - started, 3), http_status=response.status_code)
    env = OUT / f"{name}-http-body.txt"
    env.write_bytes(response.content)
    dump(LEDGER, ledger)
    raw = response.json()
    dump(OUT / f"{name}-raw.json", raw)
    return raw, row, lambda: dump(LEDGER, ledger)


def reconcile_m4(raw, row, save, name):
    if row["http_status"] >= 400:
        rejected = row["http_status"] in {400, 401, 402, 403, 404, 422}
        if rejected and not raw.get("usage") and not raw.get("id"):
            row.update(unknown_usd="0", state="rejected-before-inference")
        save()
        raise ValueError(f"M4 HTTP {row['http_status']}")
    for pause in (0, 1, 2, 4, 8):
        time.sleep(pause)
        try:
            generation = screen.get("/generation", authenticated=True, params={"id": raw["id"]})
            break
        except httpx.HTTPStatusError as error:
            if error.response.status_code != 404:
                raise
    else:
        raise ValueError("Exact served-model receipt could not be reconciled")
    dump(OUT / f"{name}-generation.json", generation)
    usage = raw["usage"]
    cost = Decimal(str(usage["cost"]))
    assert cost == Decimal(str(generation["total_cost"]))
    review.settle(row, cost * FEE, save)
    row.update(provider_charge_usd=str(cost), fee_allowance_usd=str(cost * (FEE - 1)))
    save()
    assert raw["model"] in {ALIAS, MODEL}
    assert raw["provider"].casefold() == generation["provider_name"].casefold() == "minimax"
    providers = generation["provider_responses"]
    assert len(providers) == 1 and providers[0]["model_permaslug"] == MODEL
    assert raw["choices"][0]["finish_reason"] == generation["finish_reason"] == "stop"
    assert not generation["response_cache_source_id"]
    assert generation["num_media_prompt"] == 5 and not generation["num_input_audio_prompt"]
    assert usage["prompt_tokens"] == generation["native_tokens_prompt"]
    assert usage["completion_tokens"] == generation["native_tokens_completion"]
    reasoning = usage["completion_tokens_details"]["reasoning_tokens"]
    assert reasoning == generation["native_tokens_reasoning"]
    assert usage["total_tokens"] == usage["completion_tokens"] + usage["prompt_tokens"]
    assert 0 <= reasoning <= usage["completion_tokens"] <= 8192
    path = OUT / f"{name}-raw.json"
    normalized = video._vision._normalize_openrouter_response(
        vars(video), response={**raw, "model": MODEL}, upstream_provider=raw["provider"],
        raw_output_path=path, raw_bytes=path.read_bytes(), model=MODEL,
    )
    parsed = json.loads(normalized["output"])
    schema = video.VideoAnalysisPrediction.model_json_schema()
    assert set(parsed) == set(schema["properties"]), "Output keys differ from owner schema"
    baseline = previous.request_for("sol", frame_case())
    configured = {**baseline, "model": MODEL, "provider": "openrouter"}
    normalized["token_usage"]["reasoning_completion"] = reasoning
    return video._build_promptfoo_response(
        request=configured, response=normalized, latency_ms=round(row["seconds"] * 1000),
        cost_usd=float(cost), subject_contract_sha256=None,
    )


def run():
    freeze = read(FREEZE)
    assert all(screen.snapshot(ROOT / item["path"]) == item for item in freeze["frozen"])
    assert all(screen.snapshot(ROOT / item["path"]) == item for item in freeze["wires"].values())
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "job.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        case = frame_case()
        wire = read(OUT / "frozen-m4-request.json")
        assert wire == candidate_wire(case)
        candidate = None
        for name in ("m4", "m4-recovery"):
            try:
                raw, row, save = physical("frames", name, wire, screen.auth())
            except httpx.TransportError:
                if name == "m4":
                    continue
                raise
            if row["http_status"] in {408, 429, 500, 502, 503, 504} and name == "m4":
                # Hold full uncertain exposure from the first slot. No retry for a valid answer.
                time.sleep(2)
                continue
            candidate = reconcile_m4(raw, row, save, name)
            break
        assert candidate is not None
        responses = {"m4": candidate}
        for arm in ("sol", "luna"):
            assert previous.render(arm, case) == read(OUT / f"frozen-{arm}-request.json")
        with (patch.object(review, "OUT", OUT),
              patch.object(review, "physical", physical)):
            for arm in ("sol", "luna"):
                responses[arm] = review.control(arm, case)
            results = {}
            repair_used = False
            # Position identifiers are deliberately absent from independent reviewer packets.
            for index, arm in enumerate(("luna", "m4", "sol"), start=1):
                response = responses[arm]
                packet = {"vars": case["vars"], "response": response}
                body, url, headers = previous.judge_packet(packet)
                try:
                    visual = review.judge("frames", f"review-{index:02}", body, url, headers)
                except (AssertionError, ValueError, httpx.TransportError):
                    if repair_used:
                        raise
                    repair_used = True
                    visual = review.judge("frames", "review-repair", body, url, headers)
                structural = previous.get_assert(response["output"], {"vars": case["vars"]})
                results[arm] = {
                    "structure": structural, "rubric": visual,
                    "combined": (structural["score"] + visual["score"]) / 2,
                    "cost_usd": response["cost"], "latency_ms": response["latencyMs"],
                    "answer": json.loads(response["output"]), "usage": response["tokenUsage"],
                }
                dump(EVIDENCE / "first-case.json", results)
        print("Scored arms:", ", ".join(results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("preflight", "run"))
    args = parser.parse_args()
    if args.stage == "preflight":
        preflight()
        check_route()
    else:
        run()


if __name__ == "__main__":
    main()
