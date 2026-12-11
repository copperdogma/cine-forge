#!/usr/bin/env python3
"""Scout 128 ordered-frame screen with native custody and bounded dispatch."""

from __future__ import annotations

import argparse
import base64
import fcntl
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import run_fable52_video_comparison as maintained
from PIL import Image
from run_sol62_video_comparison import count_openai, dump, owner_headers, read
from video_understanding_scorer import get_assert

ROOT = maintained.ROOT
PROVIDER = maintained.provider
EVIDENCE = ROOT / "output/evals/gpt63-astra-20261211"
FREEZE = EVIDENCE / "preflight.json"
BASE = "85dc873c53c0bc247d46ad00b47cfb85eaf1ca4b"

GROWTH, STILLNESS = "vfp_active_001", "vfp_active_003"
CALIBRATION = (GROWTH, STILLNESS)
EXPANSION = tuple(f"vfp_active_{i:03d}" for i in (2, 4, 5, 6))
CANDIDATES = ("high", "medium", "xhigh")
CONTROLS = ("sol", "luna")
MODELS = {
    **dict.fromkeys(CANDIDATES, "gpt-6.3-astra"),
    "sol": "gpt-6.1-sol",
    "luna": "gpt-6-luna",
    "opus": "claude-opus-4-6",
}
OUTPUT = {**dict.fromkeys(CANDIDATES, 16384), "sol": 4096, "luna": 1400, "opus": 8192}
GROUPS = {
    **dict.fromkeys(CANDIDATES, "candidate"),
    **dict.fromkeys(CONTROLS, "control"),
    "opus": "review",
}
INPUT = 20000
COUNT_MARGIN = 128
CAP = Decimal("16")
LIMITS = {"candidate": 10, "control": 13, "review": 22}
WORST_RATES = {
    **dict.fromkeys(CANDIDATES, (Decimal("10"), Decimal("40"))),
    "sol": (Decimal("2.50"), Decimal("10")),
    "luna": (Decimal("0.125"), Decimal("0.50")),
    "opus": (Decimal("5"), Decimal("25")),
}
RESERVES = {
    arm: (INPUT * rates[0] + OUTPUT[arm] * rates[1]) / 1_000_000
    for arm, rates in WORST_RATES.items()
}
POOL_RESERVE = {
    "candidate": 10 * RESERVES["high"],
    "control": 7 * RESERVES["sol"] + 6 * RESERVES["luna"],
    "review": 22 * RESERVES["opus"],
}


class CaptureRequest(Exception):
    pass


def matrix():
    _, prompt, configs, tests = maintained.matrix()
    configs.pop("fable52")
    configs.update(
        {
            arm: dict(
                configs["sol"], model=MODELS[arm], reasoning_effort=arm, max_tokens=OUTPUT[arm]
            )
            for arm in CANDIDATES
        }
    )
    return prompt, configs, {test["vars"]["evaluation_id"]: test for test in tests}


def prepare(arm, case):
    prompt, configs, tests = matrix()
    configs[arm]["raw_output_dir"] = str((EVIDENCE / "adapter" / arm).relative_to(ROOT))
    context = {"vars": tests[case]["vars"]}
    options = {"config": configs[arm]}
    return prompt, options, context, PROVIDER._prepare_subject_request(prompt, options, context)


def render(prepared):
    wire = {}

    def capture(url, **kwargs):
        wire.update(url=url, payload=kwargs["body"])
        raise CaptureRequest

    with patch.object(PROVIDER, "_request_json", capture):
        try:
            PROVIDER._dispatch_subject_request(prepared)
        except CaptureRequest:
            pass
    return wire


def catalog():
    requests = {
        f"https://api.openai.com/v1/models/{model}": model
        for model in set(MODELS.values()) - {MODELS["opus"]}
    }
    anthropic_url = f"https://api.anthropic.com/v1/models/{MODELS['opus']}"
    requests[anthropic_url] = MODELS["opus"]
    results = {}
    for url, model in sorted(requests.items()):
        headers = (
            owner_headers()
            if url != anthropic_url
            else {
                "x-api-key": PROVIDER._require_env("ANTHROPIC_API_KEY"),
                "anthropic-version": "2023-06-01",
            }
        )
        request = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(request, timeout=30) as response:
            assert json.load(response)["id"] == model
        results[model] = url
    return results


def review_request(row):
    # The owner helper's arm key is only used to load the same reviewed frame bytes.
    return maintained._review_request("opus", dict(row, arm="sol"))


def admit_count(count):
    assert type(count) is int and 0 < count <= INPUT - COUNT_MARGIN, count


def frozen_files():
    paths = set(maintained.frozen_files())
    paths.update(
        {
            Path(__file__),
            ROOT / "benchmarks/scripts/run_sol62_video_comparison.py",
            ROOT / "benchmarks/video_understanding/README.md",
            ROOT / "src/cine_forge/ai/model_identity.py",
            ROOT / "src/cine_forge/ai/token_usage.py",
            ROOT / "docs/evals/evidence/scout-128-astra63/contract.md",
        }
    )
    return paths


def preflight():
    if FREEZE.exists():
        verify_freeze()
        return
    assert (
        subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip() == BASE
    )
    assert sum(POOL_RESERVE.values()) <= CAP
    _, _, tests = matrix()
    truth = read(ROOT / "benchmarks/video_understanding_truth_v4/manifest.json")["cases"]
    assert list(tests) == sorted(CALIBRATION + EXPANSION)
    assert [row["clip_id"] for row in truth] == [row["vars"]["clip_id"] for row in tests.values()]
    access = catalog()
    files = frozen_files()
    rows = []
    reviews = {}
    for (case, test), reference in zip(tests.items(), truth, strict=True):
        clip = test["vars"]["clip_id"]
        meta_path = ROOT / f"benchmarks/video_understanding/{clip}/meta.json"
        meta = read(meta_path)
        assert meta["rights"] == "Project-owned synthetic benchmark asset"
        assert meta["sampled_frame_sha256"] == reference["sampled_frame_sha256"]
        unique_frames = {STILLNESS: 1, "vfp_active_004": 2}.get(case, 5)
        assert len(set(meta["sampled_frame_sha256"])) == meta["unique_sampled_frames"]
        assert meta["unique_sampled_frames"] == unique_frames
        sample_path = ROOT / (
            f"docs/evals/evidence/story-236-fable5220261109/native-sol-{case}.json"
        )
        files.add(sample_path)
        review, review_url, _ = review_request(read(sample_path))
        assert review["model"] == MODELS["opus"] and review["max_tokens"] == OUTPUT["opus"]
        assert len(review["messages"]) == 1 and "cache_control" not in json.dumps(review)
        count = maintained.count_review(review)
        admit_count(count)
        review_path = EVIDENCE / "wires" / f"{case}-review-template.json"
        dump(review_path, {"url": review_url, "payload": review})
        reviews[case] = {"input_tokens": count, "wire": maintained.inventory(review_path)}
        arms = ("high", "medium", *CONTROLS)
        if case == GROWTH:
            arms += ("xhigh",)
        counts = {}
        for arm in arms:
            _, _, _, prepared = prepare(arm, case)
            frames = prepared["packet"]["frames"]
            assert [maintained.inventory(f["path"])["sha256"] for f in frames] == (
                meta["sampled_frame_sha256"]
            )
            wire = render(prepared)
            payload = wire["payload"]
            assert wire["url"] == PROVIDER.OPENAI_RESPONSES_URL
            assert set(payload) == {
                "model",
                "input",
                "reasoning",
                "store",
                "service_tier",
                "max_output_tokens",
                "text",
            }
            assert payload["model"] == MODELS[arm] and payload["service_tier"] == "default"
            assert payload["store"] is False and payload["max_output_tokens"] == OUTPUT[arm]
            assert payload["reasoning"] == {"effort": arm if arm in CANDIDATES else "low"}
            assert payload["text"]["format"]["strict"] is True
            assert len(payload["text"]["format"]["schema"]["required"]) == 13
            assert len(payload["input"]) == 1 and payload["input"][0]["role"] == "user"
            parts = payload["input"][0]["content"]
            assert len(parts) == 11 and parts[0]["text"] == prepared["user_text"]
            assert clip not in parts[0]["text"] and meta["title"] not in parts[0]["text"]
            for i, frame in enumerate(frames):
                with Image.open(frame["path"]) as picture:
                    assert picture.size == (640, 360) and picture.format == "JPEG"
                assert parts[2 * i + 1]["text"] == f"frame_index: {i}"
                part = parts[2 * i + 2]
                assert part["detail"] == "high" and part["image_url"].startswith("data:image/jpeg;")
                assert (
                    base64.b64decode(part["image_url"].split(",", 1)[1])
                    == frame["path"].read_bytes()
                )
                assert (
                    review["messages"][0]["content"][2 * i + 1]["source"]["data"] == frame["base64"]
                )
            if MODELS[arm] not in counts:
                counts[MODELS[arm]] = count_openai(wire)
            count = counts[MODELS[arm]]
            admit_count(count)
            wire_path = EVIDENCE / "wires" / f"{case}-{arm}.json"
            dump(wire_path, wire)
            rows.append(
                {
                    "case": case,
                    "arm": arm,
                    "input_tokens": count,
                    "reserve_usd": str(RESERVES[arm]),
                    "wire": maintained.inventory(wire_path),
                }
            )
        print(case, "original frame bytes verified and native packets counted", flush=True)
    assert len({row["wire"]["sha256"] for row in rows}) == 25
    dump(
        FREEZE,
        {
            "base": BASE,
            "access": access,
            "files": [maintained.inventory(p) for p in sorted(files)],
            "subjects": rows,
            "review_templates": reviews,
            "calibration": CALIBRATION,
            "reserve_cases": EXPANSION,
            "models": MODELS,
            "output_caps": OUTPUT,
            "input_cap": INPUT,
            "bounds_usd": {key: str(value) for key, value in POOL_RESERVE.items()},
            "total_reserve_usd": str(sum(POOL_RESERVE.values())),
            "cap_usd": str(CAP),
            "physical_call_limits": LIMITS,
            "recovery": "One operational repeat per pool, never a valid scored outcome or xhigh.",
            "request_groups": "Independent foreground single-turn calls, serial and locked.",
            "cache": "No subject-result/reviewer cache. Meter returned provider input-cache usage.",
            "fixtures": "All 30 original JPEGs are authored CineForge synthetic benchmark assets.",
        },
    )


def verify_freeze():
    freeze = read(FREEZE)
    items = (
        freeze["files"]
        + [row["wire"] for row in freeze["subjects"]]
        + [row["wire"] for row in freeze["review_templates"].values()]
    )
    for item in items:
        assert maintained.inventory(ROOT / item["path"]) == item, item["path"]


def ledger():
    path = EVIDENCE / "ledger.json"
    return read(path) if path.exists() else []


def reserve(name, arm, recovery):
    rows = ledger()
    group = GROUPS[arm]
    physical = name + ("-recovery" if recovery else "")
    assert not any(row["name"] == physical for row in rows), f"Already reserved: {physical}"
    if recovery:
        prior = next(row for row in rows if row["name"] == name)
        assert prior["state"] == "reserved" or (EVIDENCE / f"{name}-raw.json").exists()
        assert not any(row["recovery"] and row["group"] == group for row in rows)
        assert arm != "xhigh"
    assert sum(row["group"] == group for row in rows) < LIMITS[group]
    bound = RESERVES[arm]
    assert sum(Decimal(row["exposure_usd"]) for row in rows) + bound <= CAP
    rows.append(
        {
            "name": physical,
            "arm": arm,
            "group": group,
            "recovery": recovery,
            "state": "reserved",
            "reserve_usd": str(bound),
            "exposure_usd": str(bound),
        }
    )
    dump(EVIDENCE / "ledger.json", rows)
    return physical


def settle(physical, dollars):
    rows = ledger()
    row = next(row for row in rows if row["name"] == physical)
    assert 0 <= dollars <= Decimal(row["reserve_usd"]), physical
    if row["state"] == "settled":
        assert Decimal(row["exposure_usd"]) == dollars
        return
    row.update(state="settled", exposure_usd=str(dollars))
    dump(EVIDENCE / "ledger.json", rows)


def transmit(name, arm, url, headers, body, recovery):
    physical = name + ("-recovery" if recovery else "")
    raw_path = EVIDENCE / f"{physical}-raw.json"
    timing_path = EVIDENCE / f"{physical}-timing.json"
    if raw_path.exists() and timing_path.exists():
        assert any(row["name"] == physical and row["arm"] == arm for row in ledger())
        return physical, raw_path, read(raw_path), read(timing_path)
    assert reserve(name, arm, recovery) == physical
    start = time.monotonic()
    try:
        raw = PROVIDER._request_json(
            url, body=body, headers=headers, timeout_seconds=180, raw_output_path=raw_path
        )
    except Exception as exc:
        dump(
            EVIDENCE / f"{physical}-failure.json",
            {
                "class": type(exc).__name__,
                "status": getattr(exc, "status_code", getattr(exc, "code", None)),
            },
        )
        raise
    elapsed = round((time.monotonic() - start) * 1000)
    dump(timing_path, elapsed)
    return physical, raw_path, raw, elapsed


def subject(arm, case, recovery):
    name = f"{case}-{arm}"
    receipt = EVIDENCE / f"{name}-subject.json"
    assert not receipt.exists(), f"Use the saved subject receipt: {receipt.name}"
    prompt, options, context, prepared = prepare(arm, case)
    wire = read(EVIDENCE / "wires" / f"{name}.json")
    assert render(prepared) == wire
    physical, raw_path, raw, elapsed = transmit(
        name,
        arm,
        wire["url"],
        {**owner_headers(), "Content-Type": "application/json"},
        wire["payload"],
        recovery,
    )
    assert raw["model"] == MODELS[arm] and raw["id"]
    assert raw["service_tier"] == "default"
    usage, inputs, outputs, _, _, _, cost = PROVIDER._provider_support.openai_usage_and_cost(
        vars(PROVIDER), raw, MODELS[arm]
    )
    assert inputs <= INPUT and outputs <= OUTPUT[arm]
    settle(physical, Decimal(str(round(cost, 11))))
    assert raw["reasoning"]["effort"] == wire["payload"]["reasoning"]["effort"]

    def replay(url, **kwargs):
        assert {"url": url, "payload": kwargs["body"]} == wire
        return raw

    with patch.object(PROVIDER, "_request_json", replay):
        response = PROVIDER.call_api(prompt, options, context)
    assert not response.get("error"), "Strict replay failed; inspect protected native receipt"
    answer = json.loads(response["output"])
    assert set(answer) == set(PROVIDER._VIDEO_ANALYSIS_RESPONSE_SCHEMA["required"])
    response["latencyMs"] = elapsed
    structural = get_assert(response["output"], context)
    assert not structural["reason"].startswith("Scorer parse failure")
    dump(
        receipt,
        {
            "arm": arm,
            "vars": context["vars"],
            "response": response,
            "structural": structural,
            "physical": physical,
            "raw": maintained.inventory(raw_path),
            "usage": usage,
            "parity": "Live body and complete native envelope replayed through call_api.",
        },
    )
    print(case, arm, "structure", structural["score"], "cost", cost, "ms", elapsed, flush=True)


def judge(arm, case, recovery):
    name = f"{case}-{arm}-opus"
    receipt = EVIDENCE / f"{name}.json"
    assert not receipt.exists(), f"Use the saved blind review: {receipt.name}"
    row = read(EVIDENCE / f"{case}-{arm}-subject.json")
    body, url, headers = review_request(row)
    template = read(EVIDENCE / "wires" / f"{case}-review-template.json")
    assert url == template["url"]
    # Only the answer bytes vary. All source images, rubric, and controls match.
    actual_text = body["messages"][0]["content"][-1]["text"]
    template_text = template["payload"]["messages"][0]["content"][-1]["text"]
    assert actual_text.startswith("<Output>\n" + row["response"]["output"] + "\n</Output>\n")
    assert actual_text.split("\n</Output>\n", 1)[1] == template_text.split("\n</Output>\n", 1)[1]
    body["messages"][0]["content"][-1]["text"] = template_text
    assert body == template["payload"]
    body["messages"][0]["content"][-1]["text"] = actual_text
    count = maintained.count_review(body)
    admit_count(count)
    stem = name + ("-recovery" if recovery else "")
    dump(EVIDENCE / f"{stem}-request.json", {"url": url, "payload": body, "count": count})
    physical, raw_path, raw, elapsed = transmit(name, "opus", url, headers, body, recovery)
    assert raw["model"] == MODELS["opus"] and raw["id"]
    usage = raw["usage"]
    assert not usage.get("cache_creation_input_tokens") and not usage.get("cache_read_input_tokens")
    inputs, outputs = usage["input_tokens"], usage["output_tokens"]
    assert type(inputs) is int and type(outputs) is int
    assert 0 < inputs <= INPUT and 0 <= outputs <= OUTPUT["opus"]
    dollars = Decimal(inputs * 5 + outputs * 25) / 1_000_000
    settle(physical, dollars)
    assert raw["stop_reason"] == "end_turn"
    texts = [part["text"] for part in raw["content"] if part["type"] == "text"]
    assert len(texts) == 1
    answer = json.loads(texts[0])
    assert set(answer) == {"score", "reason"} and type(answer["score"]) in (int, float)
    assert 0 <= answer["score"] <= 1 and isinstance(answer["reason"], str) and answer["reason"]
    structure = row["structural"]["score"]
    dump(
        receipt,
        {
            **answer,
            "structure": structure,
            "combined": (structure + answer["score"]) / 2,
            "cost_usd": str(dollars),
            "usage": usage,
            "latency_ms": elapsed,
            "raw": maintained.inventory(raw_path),
            "physical": physical,
            "model": raw["model"],
        },
    )
    print(
        case,
        arm,
        "rubric",
        answer["score"],
        "combined",
        (structure + answer["score"]) / 2,
        flush=True,
    )


def authorize_case(arm, case):
    if arm == "xhigh":
        assert case == GROWTH
        trigger = read(EVIDENCE / "xhigh-trigger.json")
        high = read(EVIDENCE / f"{GROWTH}-high-subject.json")
        graded = read(EVIDENCE / f"{GROWTH}-high-opus.json")
        assert trigger["material_unsupported_claim"] is False
        assert isinstance(trigger["corroborated_motion_omission"], str)
        assert trigger["corroborated_motion_omission"].strip()
        assert (
            graded["structure"] >= 0.65 and graded["score"] >= 0.75 and graded["combined"] >= 0.75
        )
        assert high["response"]["latencyMs"] < 12000 and high["response"]["cost"] < 0.016
    elif case in EXPANSION:
        advance = read(EVIDENCE / "advance.json")
        selected = advance["frozen_arm"]
        assert advance["source_grounded"] is True
        assert arm == selected or arm in CONTROLS
        assert selected in ("high", "medium")
        for anchor in CALIBRATION:
            grade = read(EVIDENCE / f"{anchor}-{selected}-opus.json")
            assert (
                grade["structure"] >= 0.70 and grade["score"] >= 0.80 and grade["combined"] >= 0.80
            )
    else:
        assert case in CALIBRATION


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("preflight", "verify", "subject", "judge"))
    parser.add_argument("--arm", choices=(*CANDIDATES, *CONTROLS))
    parser.add_argument("--case", choices=(*CALIBRATION, *EXPANSION))
    parser.add_argument("--recover", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Run without Python optimization so spending assertions are active")
    os.umask(0o077)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    with (EVIDENCE / "run.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.mode == "preflight":
            preflight()
        else:
            verify_freeze()
            if args.mode != "verify":
                assert os.environ.get("CINEFORGE_SCOUT128_PAID") == "released"
                assert args.arm and args.case
                authorize_case(args.arm, args.case)
                dispatch = subject if args.mode == "subject" else judge
                dispatch(args.arm, args.case, args.recover)


if __name__ == "__main__":
    try:
        main()
    except (urllib.error.URLError, PROVIDER.ProviderHTTPError) as exc:
        print(
            type(exc).__name__,
            getattr(exc, "status_code", getattr(exc, "code", "")),
            file=sys.stderr,
        )
        raise SystemExit(1) from None
