#!/usr/bin/env python3
"""Scout 124 progressive strict transport screens on CineForge synthetic fixtures."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from decimal import Decimal
from pathlib import Path

import httpx as requests
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "benchmarks/providers"), str(ROOT / "src")]
import script_bible_runtime_provider as bible  # noqa: E402
import video_understanding_provider as video  # noqa: E402

OUT = ROOT / "output/evals/scout-124-glm54"
EVIDENCE = ROOT / "docs/evals/evidence/scout-124-glm54"
MODEL = "z-ai/glm-5.4-20261202"
CANONICAL_ALIAS = "z-ai/glm-5.4"
PROVIDER_TAG = "primeintellect"
PROVIDER_NAME = "PrimeIntellect"
ROUTER = "https://openrouter.ai/api/v1"
CAPS = {"frames": Decimal("11"), "script": Decimal("1.25")}
PRICES = {"prompt": 1.2, "completion": 4}
CONTEXT = 1_048_576
FROZEN = {
    "frames": (
        "benchmarks/tasks/video-understanding.yaml",
        "benchmarks/prompts/video-understanding.txt",
        "benchmarks/scorers/video_understanding_scorer.py",
        "src/cine_forge/schemas/video_analysis.py",
    ),
    "script": (
        "benchmarks/runtime_tasks/script-bible-runtime.yaml",
        "benchmarks/golden/open-frequency-script-bible.json",
        "benchmarks/scorers/script_bible_scorer.py",
        "src/cine_forge/modules/ingest/script_bible_v1/main.py",
        "tests/fixtures/ingest_inputs/open_frequency_short.fountain",
    ),
}


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    temp.replace(path)


def snapshot(path):
    data = path.read_bytes()
    return {
        "path": path.relative_to(ROOT).as_posix(),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def auth():
    return {"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"}


def get(path, *, authenticated=False, params=None):
    response = requests.get(
        ROUTER + path,
        headers=auth() if authenticated else None,
        params=params,
        timeout=30,
    )
    response.raise_for_status()
    return response.json()["data"]


def check_route():
    endpoints = get(f"/models/{MODEL}/endpoints", authenticated=True)["endpoints"]
    zdr = get("/endpoints/zdr")
    rows = [row for row in endpoints if row["name"] == f"{PROVIDER_NAME} | {MODEL}"]
    assert len(rows) == 1
    route = rows[0]
    assert route["tag"] == PROVIDER_TAG
    assert {"reasoning", "structured_outputs", "response_format"} <= set(
        route["supported_parameters"]
    )
    assert Decimal(route["pricing"]["prompt"]) == Decimal("0.0000012")
    assert Decimal(route["pricing"]["completion"]) == Decimal("0.000004")
    assert route["context_length"] == CONTEXT
    assert any(row["name"] == route["name"] and row["safety_retention"] is False for row in zdr)
    response = requests.get(ROUTER + "/key", headers=auth(), timeout=30)
    dump(
        EVIDENCE / "route.json",
        {
            "endpoint": route,
            "listed_zdr_no_safety_retention": True,
            "authenticated_key_check_http": response.status_code,
        },
    )
    response.raise_for_status()


def route_body(body):
    if "max_completion_tokens" in body:
        body["max_tokens"] = body.pop("max_completion_tokens")
    body["provider"].update(
        {
            "order": [PROVIDER_TAG],
            "only": [PROVIDER_TAG],
            "allow_fallbacks": False,
            "require_parameters": True,
            "zdr": True,
            "data_collection": "deny",
            "max_price": PRICES,
        }
    )
    assert body["model"] == MODEL and not body.get("models")
    return body


def get_frame_fixture():
    path = ROOT / FROZEN["frames"][0]
    task = yaml.safe_load(path.read_text())
    case = next(test for test in task["tests"] if test["vars"]["evaluation_id"] == "vfp_active_001")
    config = {
        "model": MODEL,
        "provider": "openrouter",
        "upstream_provider": PROVIDER_NAME,
        "request_timeout_seconds": 120,
        "reasoning_effort": "high",
        "max_tokens": 4096,
        "max_frames": 5,
        "frame_policy": "five_evenly_spaced_jpegs_v1",
        "prompt_version": "video-understanding-frame-packet-v3",
        "basePath": str(path.parent),
        "raw_output_dir": (OUT / "adapter").relative_to(ROOT).as_posix(),
    }
    prompt = (ROOT / FROZEN["frames"][1]).read_text()
    args = (prompt, {"config": config}, {"vars": case["vars"]})
    request = video._prepare_subject_request(*args)
    frames = request["packet"]["frames"]
    assert len(frames) == 5 and all(frame["mime_type"] == "image/jpeg" for frame in frames)
    assert case["vars"]["clip_id"] not in request["user_text"]
    return args, [frame["path"] for frame in frames]


def get_script_fixture():
    path = ROOT / FROZEN["script"][4]
    args = (
        "",
        {
            "config": {
                "model": MODEL,
                "reasoning_effort": "low",
                "max_tokens": 8192,
                "request_timeout_seconds": 120,
            }
        },
        {"vars": {"screenplay": path.read_text()}},
    )
    bible.OPENROUTER_MODEL_CONFIGS[MODEL] = {
        "provider": PROVIDER_NAME,
        "max_tokens": 16384,
        "zdr": True,
        "data_collection": "deny",
    }
    return args


def invoke(lane, intercept):
    if lane == "frames":
        args, _ = get_frame_fixture()
        original = video._request_json
        video._request_json = lambda url, **kwargs: intercept(url, kwargs["body"])
        try:
            return video.call_api(*args)
        finally:
            video._request_json = original
    args = get_script_fixture()
    original = bible._request_openrouter_json
    bible._request_openrouter_json = lambda body, **kwargs: intercept(
        ROUTER + "/chat/completions", body
    )
    try:
        return bible.call_api(*args)
    finally:
        bible._request_openrouter_json = original


class CapturedRequest(Exception):
    """Stop the maintained adapter before network dispatch."""


def capture_body(lane):
    wire = {}

    def capture(url, body):
        wire.update(url=url, body=route_body(body))
        raise CapturedRequest("offline capture")

    invoke(lane, capture)
    assert wire, "Adapter stopped before rendering"
    return wire


def preflight():
    check_route()
    for lane in CAPS:
        if (EVIDENCE / f"{lane}-ledger.json").exists():
            continue
        wire = capture_body(lane)
        dump(OUT / f"{lane}-request.json", wire)
        files = [ROOT / path for path in FROZEN[lane]]
        if lane == "frames":
            _, frames = get_frame_fixture()
            files += frames
        dump(
            EVIDENCE / f"{lane}-freeze.json",
            {
                "request": snapshot(OUT / f"{lane}-request.json"),
                "cap_usd": str(CAPS[lane]),
                "files": [snapshot(path) for path in files + [Path(__file__)]],
                "full_request_custody": "approved authored synthetic content, owner ignored output",
            },
        )


def reservation(lane, body):
    if lane == "frames":
        # Provider maximum rather than importing an unrelated model's image token count.
        tokens = CONTEXT
    else:
        # Byte-level upper bound for text + full wire schema and a 4K wrapper allowance.
        tokens = len(json.dumps(body, ensure_ascii=False).encode()) + 4096
    return Decimal(tokens) * Decimal("0.0000012") + (
        Decimal(body["max_tokens"]) * Decimal("0.000004")
    )


def qualifies_identity(raw, generation):
    returned = raw.get("model")
    generated = generation.get("model")
    return (
        raw.get("provider") == PROVIDER_NAME
        and generation.get("provider_name") == PROVIDER_NAME
        and MODEL
        in {returned, generated, generation.get("native_model"), generation.get("upstream_model")}
        and returned in {MODEL, CANONICAL_ALIAS}
        and generated in {MODEL, CANONICAL_ALIAS}
    )


def run(lane):
    frozen = json.loads((EVIDENCE / f"{lane}-freeze.json").read_text())
    assert all(snapshot(ROOT / item["path"]) == item for item in frozen["files"])
    path = OUT / f"{lane}-request.json"
    assert snapshot(path) == frozen["request"]
    wire = json.loads(path.read_text())
    assert wire == capture_body(lane)
    ledger_path = EVIDENCE / f"{lane}-ledger.json"
    assert not ledger_path.exists(), "Reserved request exists; do not duplicate dispatch."
    reserve = reservation(lane, wire["body"])
    assert reserve < CAPS[lane], "Request reserve exceeds lane ceiling"
    row = {
        "attempt": "strict-first",
        "reserved_usd": str(reserve),
        "unknown_usd": str(reserve),
        "settled_usd": "0",
        "state": "reserved",
    }
    dump(ledger_path, row)
    started = time.perf_counter()
    response = requests.post(wire["url"], headers=auth(), json=wire["body"], timeout=120)
    latency = round(time.perf_counter() - started, 3)
    raw = response.json()
    dump(OUT / f"{lane}-raw.json", raw)
    outcome = {
        "http_status": response.status_code,
        "latency_seconds": latency,
        "receipt": snapshot(OUT / f"{lane}-raw.json"),
    }
    row.update(http_status=response.status_code, latency_seconds=latency)
    dump(ledger_path, row)
    if not response.is_success:
        # This route reports pre-invocation filter/auth/unsupported-parameter errors without usage.
        error = raw.get("error", {})
        if (
            response.status_code in {400, 401, 402, 403, 404, 422}
            and not raw.get("usage")
            and not raw.get("id")
        ):
            row.update(state="rejected-before-inference", unknown_usd="0")
        outcome["provider_error"] = error
    else:
        generation = None
        for delay in (0, 1, 2, 4):
            time.sleep(delay)
            try:
                generation = get("/generation", authenticated=True, params={"id": raw["id"]})
                break
            except requests.HTTPError as exc:
                if exc.response.status_code != 404:
                    raise
        dump(OUT / f"{lane}-generation.json", generation)
        usage = raw.get("usage", {})
        choice = (raw.get("choices") or [{}])[0]
        outcome.update(
            {
                "reported_model": raw.get("model"),
                "provider": raw.get("provider"),
                "request_id": raw.get("id"),
                "finish_reason": choice.get("finish_reason"),
                "usage": usage,
                "generation": generation,
            }
        )
        if generation and isinstance(usage.get("cost"), (int, float)):
            cost = Decimal(str(usage["cost"]))
            if cost == Decimal(str(generation["total_cost"])) and 0 <= cost <= reserve:
                row.update(state="settled", unknown_usd="0", settled_usd=str(cost))
        if generation and qualifies_identity(raw, generation):
            replayed = False

            def replay(url, body):
                nonlocal replayed
                assert {"url": url, "body": route_body(body)} == wire
                replayed = True
                # Preserve the original receipt. The local adapter has no dated alias mapping.
                return {**raw, "model": MODEL}

            result = invoke(lane, replay)
            outcome["exact_dated_identity_proven"] = True
            outcome["adapter_replayed"] = replayed
            outcome["adapter_error"] = result.get("error")
            dump(OUT / f"{lane}-adapter-result.json", result)
        else:
            outcome["exact_dated_identity_proven"] = False
    dump(ledger_path, row)
    dump(EVIDENCE / f"{lane}-transport.json", outcome)
    print(lane, response.status_code, "latency", latency, "ledger", row["state"])


if __name__ == "__main__":
    action = sys.argv[1]
    if action == "preflight":
        preflight()
    else:
        assert action in CAPS
        run(action)
