"""Fresh Gemini control after source clarification of a gating scorer error."""

import json
from decimal import Decimal
from unittest.mock import patch

import admitted1214 as a

s = a.s
r = a.review
read = a.o.read
assert __debug__
cfg = s.yaml.safe_load((s.ROOT / s.FROZEN["script"][0]).read_text())
control = next(x["config"] for x in cfg["providers"] if x["label"] == "Gemini 3.5 Flash-Lite")
control = dict(control, max_retries=0, request_timeout_seconds=120)
assert control["max_tokens"] == 65536 and control["thinking_level"] == "minimal"
script = r.SOURCE.read_text()
prompt = s.bible.EXTRACTION_PROMPT.format(script_text=script)
assert prompt == read(s.OUT / "script-request.json")["body"]["messages"][0]["content"]
wallet = s.EVIDENCE / "script-gemini-ledger.json"
reserve = Decimal(".250")
wirepath = s.OUT / "gemini-request.json"
rawpath = s.OUT / "gemini-raw.json"
original = s.bible._llm._gemini_transport


def capture(payload, **kwargs):
    if rawpath.exists():
        assert read(wirepath) == payload
        return read(rawpath)
    assert not wallet.exists()
    assert len(json.dumps(payload).encode()) < 50000
    assert a.o.amount("script") + reserve <= s.CAPS["script"]
    s.dump(wirepath, payload)
    s.dump(wallet, dict(reserved_usd=str(reserve), unknown_usd=str(reserve), settled_usd="0"))
    raw = original(payload, **kwargs)
    s.dump(rawpath, raw)
    return raw


with patch.object(s.bible._llm, "_gemini_transport", capture):
    response = s.bible.call_api(
        "runtime marker", {"config": control}, {"vars": {"screenplay": script}}
    )
assert response.get("output") and not response.get("error")
raw = read(rawpath)
assert raw["modelVersion"] == control["model"] and raw["candidates"][0]["finishReason"] == "STOP"
row = read(wallet)
if row["unknown_usd"] != "0":
    cost = Decimal(str(response["cost"]))
    assert 0 < cost <= reserve
    row.update(unknown_usd="0", settled_usd=str(cost), latency_ms=response["latencyMs"])
    s.dump(wallet, row)
    s.dump(s.OUT / "gemini-adapter-result.json", response)
s.bible.ScriptBible.model_validate_json(response["output"])
r.assess_script = lambda: response["output"]
judge = r.judge
dump = s.dump


def redirect(path, value):
    if path.name == "script-first-case.json":
        path = s.EVIDENCE / "script-gemini-case.json"
    dump(path, value)


def renamed(lane, name, *args):
    return judge(lane, "script-gemini-opus", *args)


with patch.object(s, "dump", redirect), patch.object(r, "judge", renamed):
    r.script()
