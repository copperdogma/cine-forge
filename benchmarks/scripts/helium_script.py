"""Attempt 070. Single authored full-schema comparison, fixed blind review."""

import fcntl
import json
import os
import sys
import time
from decimal import Decimal as D
from unittest.mock import patch

import review_glm54_cineforge_screen as r

from cine_forge.ai.token_usage import validate_gemini_token_usage

assert __debug__
os.umask(0o077)
s = r.screen
b = s.bible
llm = b._llm
out = r.OUT = r.EVIDENCE = s.ROOT / "output/evals/helium-script-20261218"
out.mkdir(parents=True, exist_ok=True)
lock = (out / "lock").open("a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
s.CAPS["script"] = D("2")
model = "gemini-helium"
cfg = s.yaml.safe_load((s.ROOT / s.FROZEN["script"][0]).read_text())
control = next(x["config"] for x in cfg["providers"] if x["label"] == "Gemini 3.5 Flash-Lite")
config = dict(control, model=model, max_retries=0, max_tokens=8192, thinking_level="minimal")
source = r.SOURCE.read_text()
assert "Title: Open Frequency" in source
wallet = out / "script-ledger.json"
answer = out / "answer.json"
wire = out / "wire.json"


def transport(payload, **kw):
    assert payload.pop("_model") == model
    assert payload["contents"][0]["parts"][0]["text"] == b.EXTRACTION_PROMPT.format(
        script_text=source
    )
    g = payload["generationConfig"]
    assert g["maxOutputTokens"] == 8192 and g["thinkingConfig"]["thinkingLevel"] == "minimal"
    del g["responseSchema"]
    g["responseJsonSchema"] = b.ScriptBible.model_json_schema()
    assert "minimum" in json.dumps(g) and "maximum" in json.dumps(g)
    url = llm.GEMINI_BASE_URL + "/" + model
    if wire.exists():
        assert r.read(wire) == payload
    else:
        s.dump(wire, payload)
    if answer.exists():
        return r.read(answer)
    count = r.PROVIDER._request_json(
        url + ":countTokens",
        body={"generateContentRequest": {"model": "models/" + model, **payload}},
        headers={**r.previous.google_headers(), "Content-Type": "application/json"},
    )
    print("tokens", count["totalTokens"], flush=True)
    assert 0 < count["totalTokens"] + 4096 <= 8000
    s.dump(
        out / "matrix.json",
        dict(
            count=count,
            model=model,
            judge=r.MODEL,
            group="single",
            concurrency=1,
            cache=False,
            files=[s.snapshot(s.ROOT / p) for p in s.FROZEN["script"]],
        ),
    )
    assert sys.argv[1] == "GO" and not wallet.exists()
    row = dict(reserved_usd=".07344", unknown_usd=".07344", settled_usd="0")
    s.dump(wallet, row)
    start = time.monotonic()
    raw = r.PROVIDER._request_json(
        url + ":generateContent",
        body=payload,
        headers={**r.previous.google_headers(), "Content-Type": "application/json"},
        timeout_seconds=120,
    )
    s.dump(answer, raw)
    row["seconds"] = time.monotonic() - start
    u = raw["usageMetadata"]
    tok = validate_gemini_token_usage(
        prompt_tokens=u["promptTokenCount"],
        visible_completion_tokens=u["candidatesTokenCount"],
        total_tokens=u["totalTokenCount"],
        reasoning_completion_tokens=u.get("thoughtsTokenCount", 0),
    )
    cost = (D("1.5") * tok.prompt + D("7.5") * tok.billed_completion) / 1000000
    assert not u.get("cachedContentTokenCount") and 0 < cost <= D(".07344")
    row.update(settled_usd=str(cost), unknown_usd="0")
    s.dump(wallet, row)
    return raw


llm._GEMINI_MODELS_WITH_THINKING_LEVEL.add(model)
llm._GEMINI_MODELS_WITHOUT_SAMPLING.add(model)
llm.MODEL_PRICING_PER_M_TOKEN[model] = (1.5, 7.5)
with (
    patch.object(b, "DEFAULT_WORK_MODEL", model),
    patch.object(llm, "_gemini_transport", transport),
):
    result = b.call_api("runtime marker", {"config": config}, {"vars": {"screenplay": source}})
if sys.argv[1] == "check" and (out / "matrix.json").exists():
    sys.exit(0)
if not result.get("output"):
    print("ScriptBible adapter rejected the request or response")
    sys.exit(1)
raw = r.read(answer)
assert raw["modelVersion"] == model and raw["responseId"] and not raw.get("continuationToken")
assert len(raw["candidates"]) == 1 and raw["candidates"][0]["finishReason"] == "STOP"
texts = [
    p["text"]
    for p in raw["candidates"][0]["content"]["parts"]
    if "text" in p and not p.get("thought")
]
assert len(texts) == 1 and b.ScriptBible.model_validate_json(
    texts[0]
) == b.ScriptBible.model_validate_json(result["output"])
s.dump(out / "response.json", result)
r.assess_script = lambda: result["output"]
judge = r.judge
r.judge = lambda lane, name, *args: judge(lane, "script-helium-opus", *args)
r.script()
print(r.read(out / "script-first-case.json")["combined"])
