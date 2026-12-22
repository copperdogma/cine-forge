"""Attempt 071. Execute a single serial frozen row or preflight."""

import fcntl
import json
import os
import sys
import time
from decimal import Decimal as D
from unittest.mock import patch

import helium_frames as h
import review_glm54_cineforge_screen as r

assert __debug__
os.umask(0o077)
m = h.maintained
b = r.screen.bible
o = m.OUT = m.EVIDENCE = m.ROOT / "output/evals/scout135"
o.mkdir(parents=True, exist_ok=True)
lock = (o / "lock").open("a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
m.CAP = D("13")
m.RESERVE.update(op56=D(".408"), sn56=D(".204"), sol=D(".091"), luna=D(".0032"), opus=D(".33"))
orig = m.matrix
models = {"op56": "claude-opus-5-6", "sn56": "claude-sonnet-5-6"}


def matrix():
    t, p, c, tests = orig()
    for arm, model in models.items():
        c[arm] = dict(c["fable52"], model=model, reasoning_effort="medium", max_tokens=16384)
    return t, p, c, tests


m.matrix = matrix
t, p, c, tests = matrix()
test = tests[0]
assert test["vars"]["evaluation_id"] == "vfp_active_001"


def render(a):
    with patch.object(h, "configured", matrix):
        return h.render(a, test)


def script(a, diag=False):
    schema = b.ScriptBible.model_json_schema()
    if "closed" in sys.argv:
        schema = b._to_openai_strict_schema(schema)
    if diag:
        schema = b._anthropic_schema(schema)
    return dict(
        model=models[a],
        messages=[
            dict(role="user", content=b.EXTRACTION_PROMPT.format(script_text=r.SOURCE.read_text()))
        ],
        max_tokens=8192,
        output_config=dict(effort="low", format=dict(type="json_schema", schema=schema)),
    )


def count(body):
    return m.count_review({"system": "", **body})


if sys.argv[1] == "check":
    for a in [*models, "sol", "luna"]:
        w = render(a)
        body = w["payload"]
        n = count(body) if a in models else h.count_openai(w)
        print(a, n, body.keys(), body.get("max_tokens"), count(script(a)) if a in models else "")
        h.dump(
            o / (a + "-preflight.json"),
            dict(
                wire=w,
                count=n,
                script=script(a) if a in models else None,
                judge=r.MODEL,
                cache=False,
                concurrency=1,
            ),
        )
if sys.argv[1] == "frame":
    a = sys.argv[2]
    pre = h.read(o / (a + "-preflight.json"))
    assert pre["wire"] == render(a) and 0 < pre["count"] < 10000
    row = m.subject(a, test, native=True)
    m.replay_parity(row)
    s = h.get_assert(row["response"]["output"], {"vars": test["vars"]})
    j = m.review("opus", row)
    h.dump(
        o / (a + "-score.json"), dict(structure=s, rubric=j, combined=(s["score"] + j["score"]) / 2)
    )
    print(s["score"], j["reason"], row["response"]["output"][:320])
if sys.argv[1] == "script":
    a = sys.argv[2]
    diag = "diag" in sys.argv
    name = "script-" + a + ("-diag" if diag else "-closed" if "closed" in sys.argv else "")
    d = r.OUT = r.EVIDENCE = o / name
    d.mkdir(exist_ok=True)
    body = script(a, diag)
    if "closed" in sys.argv:
        assert "minimum" in json.dumps(body) and "maximum" in json.dumps(body)
    elif not diag:
        assert body == h.read(o / (a + "-preflight.json"))["script"]

    def physical(label, w, arm, rate):
        file = d / (label + ".json")
        if not file.exists():
            assert 0 < count(w) < 15000
            h.dump(d / (label + "-wire.json"), w)
            m.begin(name + label, arm)
            start = time.monotonic()
            try:
                raw = b._request_json(w, timeout_seconds=150)
            except RuntimeError as e:
                if "HTTP error 400" in str(e):
                    h.dump(d / "error.json", dict(reason=str(e)[:450]))
                    m.settle(name + label, 0)
                raise
            h.dump(file, dict(raw=raw, seconds=time.monotonic() - start))
            u = raw["usage"]
            assert not u.get("cache_creation_input_tokens") and not u.get("cache_read_input_tokens")
            assert 0 < u["input_tokens"] <= 20000 and 0 < u["output_tokens"] <= 8192
            m.settle(name + label, D(rate * (u["input_tokens"] + 5 * u["output_tokens"])) / 1000000)
        assert h.read(d / (label + "-wire.json")) == w
        raw = h.read(file)["raw"]
        assert raw["model"] == w["model"] and raw["id"] and raw["stop_reason"] == "end_turn"
        (text,) = [x["text"] for x in raw["content"] if x["type"] == "text"]
        return text, raw

    text, raw = physical("subject", body, a, 4 if a == "op56" else 2)

    def adapter(**kw):
        assert (
            kw["model"] == models[a]
            and kw["prompt"] == body["messages"][0]["content"]
            and kw["response_schema"] == b.ScriptBible
            and kw["max_tokens"] == 8192
        )
        return b.ScriptBible.model_validate_json(text), dict(
            **raw["usage"],
            returned_model=raw["model"],
            request_id=raw["id"],
            finish_reason=raw["stop_reason"],
            reasoning_effort="low",
            reported_cost_usd=float(
                next(x["accounted_usd"] for x in m.ledger() if x["name"] == name + "subject")
            ),
        )

    with patch.object(b, "call_llm", adapter):
        res = b.call_api(
            "runtime marker",
            {"config": dict(model=models[a], max_tokens=8192)},
            {"vars": {"screenplay": r.SOURCE.read_text()}},
        )
    assert res["output"], res.get("error")
    h.dump(d / "replay.json", res)
    r.assess_script = lambda: res["output"]
    r.judge = lambda lane, n, w, *args: json.loads(physical("judge", w, "opus", 5)[0])
    r.script()
    result = h.read(d / "script-first-case.json")
    print(result["combined"], result["rubric"])
