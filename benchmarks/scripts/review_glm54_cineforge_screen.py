#!/usr/bin/env python3
"""Reconcile the saved GLM receipts and run the selected first-case controls."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import time
from decimal import Decimal
from unittest.mock import patch

import httpx
import run_glm54_cineforge_screen as screen
import run_neon_video_comparison as previous
import script_bible_scorer as bible_score

OUT = screen.OUT
EVIDENCE = screen.EVIDENCE
PROVIDER = screen.video
MODEL = "claude-opus-4-6"
RESERVES = {"sol": Decimal(".09096"), "luna": Decimal(".0032"), "opus": Decimal(".3048")}
SOURCE = screen.ROOT / screen.FROZEN["script"][4]


def read(path):
    return json.loads(path.read_text())


def assess_script():
    raw = read(OUT / "script-raw.json")
    generation = read(OUT / "script-generation.json")
    ledger_path = EVIDENCE / "script-ledger.json"
    ledger = read(ledger_path)
    assert screen.qualifies_identity(raw, generation)
    assert generation["provider_responses"][0]["model_permaslug"] == screen.MODEL
    assert raw["choices"][0]["finish_reason"] == generation["finish_reason"] == "stop"
    usage = raw["usage"]
    assert generation["native_tokens_prompt"] == usage["prompt_tokens"]
    assert generation["native_tokens_completion"] == usage["completion_tokens"]
    reported_reasoning = usage["completion_tokens_details"]["reasoning_tokens"]
    assert generation["native_tokens_reasoning"] == reported_reasoning
    assert usage["total_tokens"] == usage["completion_tokens"] + usage["prompt_tokens"]
    assert not generation["response_cache_source_id"]
    cost = Decimal(str(usage["cost"]))
    assert cost == Decimal(str(generation["total_cost"]))
    assert 0 <= cost <= Decimal(ledger["reserved_usd"])
    # The original runner persisted the body before its HTTP response API mismatch.
    # Recover valid terminal usage from the existing receipt without another POST.
    ledger.update(
        state="settled",
        unknown_usd="0",
        settled_usd=str(cost),
        http_status=200,
        timing_metric="provider_generation_time",
        provider_generation_ms=generation["generation_time"],
    )
    screen.dump(ledger_path, ledger)
    wire = read(OUT / "script-request.json")

    def replay(url, body):
        assert wire == {"url": url, "body": screen.route_body(body)}
        return {**raw, "model": screen.MODEL}

    replayed = screen.invoke("script", replay)
    assert replayed.get("output") and not replayed.get("error"), replayed.get("error")
    answer = raw["choices"][0]["message"]["content"]
    assert json.loads(replayed["output"]) == json.loads(answer)
    screen.dump(OUT / "script-adapter-result.json", replayed)
    return answer


def physical(lane, name, wire, headers):
    path = EVIDENCE / f"{lane}-review-ledger.json"
    ledger = read(path) if path.exists() else {}
    if name in ledger:
        row = ledger[name]
        assert row["unknown_usd"] == "0", f"Outstanding reservation for {name}"
        assert read(OUT / f"{name}-request.json") == wire
        return read(OUT / f"{name}-raw.json"), row, lambda: None
    reserve = RESERVES[name] if name in RESERVES else RESERVES["opus"]
    subject = read(EVIDENCE / f"{lane}-ledger.json")
    posted = Decimal(subject["settled_usd"]) + Decimal(subject["unknown_usd"])
    posted += sum(
        Decimal(row["settled_usd"]) + Decimal(row["unknown_usd"]) for row in ledger.values()
    )
    assert posted + reserve <= screen.CAPS[lane], "Lane cap blocks next reservation"
    row = {"reserved_usd": str(reserve), "unknown_usd": str(reserve), "settled_usd": "0"}
    ledger[name] = row
    screen.dump(OUT / f"{name}-request.json", wire)
    screen.dump(path, ledger)
    start = time.monotonic()
    response = httpx.post(wire["url"], headers=headers, json=wire["payload"], timeout=105)
    raw = response.json()
    screen.dump(OUT / f"{name}-raw.json", raw)
    row.update(seconds=round(time.monotonic() - start, 3), http_status=response.status_code)
    screen.dump(path, ledger)
    response.raise_for_status()
    return raw, row, lambda: screen.dump(path, ledger)


def settle(row, cost, write):
    assert 0 <= cost <= Decimal(row["reserved_usd"])
    row.update(unknown_usd="0", settled_usd=str(cost))
    write()


def control(arm, case):
    wire = previous.render(arm, case)
    n = previous.count_openai(wire)
    assert 0 < n + 128 <= 20_000
    before = previous.request_for(arm, case)
    parts = previous.verify_openai_wire(arm, wire["payload"], before)
    frame_hashes = [
        hashlib.sha256(frame["path"].read_bytes()).hexdigest()
        for frame in before["packet"]["frames"]
    ]
    observed = [
        hashlib.sha256(base64.b64decode(part["image_url"].split(",", 1)[1])).hexdigest()
        for part in parts[2::2]
    ]
    assert observed == frame_hashes
    raw, row, write = physical("frames", arm, wire, previous.owner_headers())
    row["admitted_input_tokens"] = n
    assert raw["model"] == before["model"] and raw.get("service_tier") == "default"
    usage, inputs, outputs, _, _, _, cost = PROVIDER._provider_support.openai_usage_and_cost(
        vars(PROVIDER), raw, raw["model"]
    )
    assert inputs <= 20_000 and outputs <= wire["payload"]["max_output_tokens"]
    settle(row, Decimal(str(cost)), write)
    _, prompt, configs, _ = previous.configured()
    config = {**configs[arm], "raw_output_dir": (OUT / arm).relative_to(screen.ROOT).as_posix()}

    def replay(url, **kwargs):
        assert wire == {"url": url, "payload": kwargs["body"]}
        return raw

    with patch.object(PROVIDER, "_request_json", replay):
        response = PROVIDER.call_api(prompt, {"config": config}, {"vars": case["vars"]})
    assert not response.get("error"), response.get("error")
    response.update(latencyMs=round(row["seconds"] * 1000), cost=float(cost))
    screen.dump(OUT / f"{arm}-adapter-result.json", response)
    return response


def judge(lane, name, body, url, headers):
    count = previous.maintained.count_review(body)
    assert 0 < count + 128 <= 20_000
    raw, row, write = physical(lane, name, {"url": url, "payload": body}, headers)
    assert raw["model"] == MODEL and raw.get("id")
    usage = raw["usage"]
    assert not usage.get("cache_read_input_tokens") and not usage.get("cache_creation_input_tokens")
    assert usage["input_tokens"] <= 20_000 and usage["output_tokens"] <= 8192
    settle(row, Decimal(usage["input_tokens"] * 5 + usage["output_tokens"] * 25) / 1_000_000, write)
    assert raw["stop_reason"] == "end_turn"
    text = next(part["text"] for part in raw["content"] if part["type"] == "text")
    answer = json.loads(text)
    assert 0 <= answer["score"] <= 1 and answer["reason"]
    answer.update(input_tokens=count, request_id=raw["id"])
    return answer


def frames():
    _, _, _, cases = previous.configured()
    case = next(item for item in cases if item["vars"]["evaluation_id"] == "vfp_active_001")
    first = read(EVIDENCE / "frames-transport.json")
    generation = first["generation"]
    assert first["adapter_replayed"] and first["exact_dated_identity_proven"]
    assert generation["provider_responses"][0]["model_permaslug"] == screen.MODEL
    assert generation["num_media_prompt"] == 5 and not generation["num_input_audio_prompt"]
    assert not generation["response_cache_source_id"]
    native = first["usage"]
    assert native["prompt_tokens"] == generation["native_tokens_prompt"]
    assert native["completion_tokens"] == generation["native_tokens_completion"]
    reported_reasoning = native["completion_tokens_details"]["reasoning_tokens"]
    assert generation["native_tokens_reasoning"] == reported_reasoning
    glm = read(OUT / "frames-adapter-result.json")
    glm.update(latencyMs=round(first["latency_seconds"] * 1000))
    responses = {"glm": glm, "sol": control("sol", case), "luna": control("luna", case)}
    results = {}
    for arm, response in responses.items():
        blind = {"vars": case["vars"], "response": response}
        body, url, headers = previous.judge_packet(blind)
        visual = judge("frames", f"frames-{arm}-opus", body, url, headers)
        structural = previous.get_assert(response["output"], {"vars": case["vars"]})
        results[arm] = {
            "structure": structural,
            "rubric": visual,
            "combined": (structural["score"] + visual["score"]) / 2,
            "cost_usd": response["cost"],
            "latency_ms": response["latencyMs"],
            "answer": json.loads(response["output"]),
        }
        screen.dump(EVIDENCE / "frames-first-case.json", results)


def script():
    answer = assess_script()
    path = screen.ROOT / screen.FROZEN["script"][0]
    cfg = screen.yaml.safe_load(path.read_text())
    case = next(item for item in cfg["tests"] if "Open Frequency" in item["description"])
    variables = {**case["vars"], "screenplay": SOURCE.read_text()}
    structural = bible_score.get_assert(answer, {"vars": variables})
    rubric = case["assert"][1]["value"]
    for key in ("screenplay", "ending_contract"):
        rubric = rubric.replace("{{" + key + "}}", variables[key])
    body = {
        "model": MODEL,
        "max_tokens": 8192,
        "system": "Return a score from 0 to 1 and a concise reason. Evaluate impartially.",
        "messages": [{"role": "user", "content": f"<Output>\n{answer}\n</Output>\n\n{rubric}"}],
        "output_config": {
            "format": {"type": "json_schema", "schema": previous.maintained.JUDGE_SCHEMA}
        },
    }
    headers = {"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"}
    review = judge("script", "script-glm-opus", body, PROVIDER.ANTHROPIC_MESSAGES_URL, headers)
    screen.dump(
        EVIDENCE / "script-first-case.json",
        {
            "structure": structural,
            "rubric": review,
            "combined": (structural["score"] + review["score"]) / 2,
            "exact_adapter_replay": True,
            "source": screen.snapshot(SOURCE),
            "prior_key_count": len(json.loads(answer)),
            "answer": json.loads(answer),
        },
    )


if __name__ == "__main__":
    import sys

    assert sys.argv[1] in {"frames", "script"}
    globals()[sys.argv[1]]()
