"""Review valid DeepSeek receipts with Attempt 064's blind scoring protocol."""

import json
import sys

import admitted1214 as a

s = a.s
r = a.review
read = a.o.read


def qualify(lane):
    raw = read(s.OUT / f"{lane}-raw.json")
    first = read(s.EVIDENCE / f"{lane}-transport.json")
    g = first["generation"]
    usage = first["usage"]
    assert first["provider"] == g["provider_name"] == "DeepSeek"
    assert g["provider_responses"][0]["model_permaslug"] == s.CANONICAL_ALIAS
    assert len(g["provider_responses"]) == 1
    assert raw["model"] in (s.MODEL, s.CANONICAL_ALIAS)
    assert first["finish_reason"] == g["finish_reason"] == "stop"
    assert not g["response_cache_source_id"]
    assert usage["prompt_tokens"] == g["native_tokens_prompt"]
    assert usage["completion_tokens"] == g["native_tokens_completion"]
    assert usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"]
    reason = usage["completion_tokens_details"]["reasoning_tokens"]
    assert reason == g["native_tokens_reasoning"] and 0 <= reason < usage["completion_tokens"]
    assert first["adapter_replayed"] and not first.get("adapter_error")
    response = read(s.OUT / f"{lane}-adapter-result.json")
    assert json.loads(response["output"]) == json.loads(raw["choices"][0]["message"]["content"])
    assert read(s.EVIDENCE / f"{lane}-ledger.json")["state"] == "settled"
    if lane == "frames":
        assert g["num_media_prompt"] == 5 and not g["num_input_audio_prompt"]
    response.update(latencyMs=round(first["latency_seconds"] * 1000), cost=usage["cost"])
    return response


def frames():
    case = next(
        t for t in r.previous.configured()[3] if t["vars"]["evaluation_id"] == "vfp_active_001"
    )
    results = {}
    for label in ("deepseek", "sol", "luna"):
        if label == "deepseek":
            response = qualify("frames")
        else:
            assert r.previous.render(label, case) == read(s.OUT / f"{label}-freeze.json")
            response = r.control(label, case)
        packet = r.previous.judge_packet(dict(vars=case["vars"], response=response))
        visual = r.judge("frames", f"frames-{label}-opus", *packet)
        structure = r.previous.get_assert(response["output"], {"vars": case["vars"]})
        results[label] = dict(
            structure=structure,
            rubric=visual,
            combined=(structure["score"] + visual["score"]) / 2,
            cost_usd=response["cost"],
            latency_ms=response["latencyMs"],
            answer=json.loads(response["output"]),
        )
        s.dump(s.EVIDENCE / "frames-first-case.json", results)
        print(label, results[label]["combined"])


if __name__ == "__main__":
    assert __debug__
    lane = sys.argv[1]
    if lane == "script":
        response = qualify("script")
        r.assess_script = lambda: response["output"]
        r.script()
    elif lane == "frames":
        frames()
