"""Offline validation, separate source adjudication and receipt inventory, Attempt 069."""

import json
from decimal import Decimal as D

from review_admitted1214 import a, qualify, r, read, s

ev = s.EVIDENCE
base = a.o.base
out = s.OUT
assert __debug__
frames = read(ev / "frames-first-case.json")
case = next(t for t in r.previous.configured()[3] if t["vars"]["evaluation_id"] == "vfp_active_001")
script_tests = s.yaml.safe_load((s.ROOT / s.FROZEN["script"][0]).read_text())["tests"]
script = next(t for t in script_tests if "Open Frequency" in t["description"])
source = r.SOURCE.read_text()
ctx = {"vars": dict(script["vars"], screenplay=source)}
for lane in s.CAPS:
    freeze = read(ev / f"{lane}-freeze.json")
    for item in freeze["files"] + [freeze["request"]]:
        assert s.snapshot(s.ROOT / item["path"]) == item
    assert s.capture_body(lane) == read(out / f"{lane}-request.json")
    assert read(out / f"{lane}-request.json") == read(
        s.ROOT / "output/evals/scout-129-upstream1214/opening" / f"{lane}-request.json"
    )
    valid = qualify(lane)
    assert valid["output"] and not valid.get("error")
    assert a.o.amount(lane) <= s.CAPS[lane]


def check_judge(row, name):
    raw = read(out / f"{name}-raw.json")
    assert raw["model"] == r.MODEL and raw["stop_reason"] == "end_turn"
    result = json.loads(next(c["text"] for c in raw["content"] if c["type"] == "text"))
    assert result["score"] == row["rubric"]["score"]
    assert result["reason"] == row["rubric"]["reason"]
    assert row["combined"] == (result["score"] + row["structure"]["score"]) / 2
    assert raw["id"] == row["rubric"]["request_id"]


for name in ("deepseek", "sol", "luna"):
    row = frames[name]
    prefix = "frames" if name == "deepseek" else name
    content = read(out / f"{prefix}-adapter-result.json")["output"]
    assert json.loads(content) == row["answer"]
    assert r.previous.get_assert(content, {"vars": case["vars"]}) == row["structure"]
    check_judge(row, f"frames-{name}-opus")
    if name != "deepseek":
        assert read(out / f"{name}-freeze.json") == read(out / f"{name}-request.json")


review = {}
for name, slot, judge in [("deepseek", "first", "glm"), ("gemini", "gemini", "gemini")]:
    row = read(ev / f"script-{slot}-case.json")
    prefix = "script" if name == "deepseek" else "gemini"
    content = read(out / f"{prefix}-adapter-result.json")["output"]
    assert json.loads(content) == row["answer"]
    assert r.bible_score.get_assert(content, ctx) == row["structure"]
    check_judge(row, f"script-{judge}-opus")
    req = read(out / f"script-{judge}-opus-request.json")["payload"]
    prompt = req["messages"][0]["content"]
    assert prompt.startswith("<Output>\n" + content + "\n</Output>")
    assert not any(x in prompt.lower() for x in ("deepseek", "gemini", "glm"))
    assert source in prompt
    flagged = [
        x
        for t in row["answer"]["themes"]
        for x in t["evidence"]
        if not r.bible_score._evidence_grounded(x, source)
    ]
    gates = row["structure"]["reason"]
    review[name] = dict(
        frozen_structure=row["structure"],
        frozen_combined=row["combined"],
        lexical_theme_flags=flagged,
        rubric=row["rubric"]["score"],
    )
    if name == "deepseek":
        assert len(flagged) == 1 and "Unknown Voice" in flagged[0]
        assert "Static spits, then settles into a thin human voice." in source
        assert "UNKNOWN VOICE (RADIO)" in source
        assert "flood of practical needs" in row["answer"]["central_conflict"]
        assert "act_boundary_grounding=1.00" in gates and "raw_score=0.9002" in gates
        # Frozen contract averages four source checks at 20% weight. Sensitivity
        # only, from rounded raw score. Do not substitute for canonical evidence.
        diagnostic = round(0.9002 + 0.05 * (1 + 1 / 16), 4)
        review[name].update(
            source="Static yields the Unknown Voice. Flood describes the many practical needs.",
            supported_themes=16,
            estimate_if_two_false_flags_resolved=diagnostic,
            estimated_combined=round((diagnostic + row["rubric"]["score"]) / 2, 5),
            limitations="One map, cassette cue and no stated origin for the portable antenna.",
        )
    else:
        assert len(flagged) == 3
        acts = row["answer"]["act_structure"]
        assert acts[1]["end_scene"] == acts[2]["start_scene"] == acts[2]["end_scene"]
        review[name].update(
            source="Overnight work and Maya bringing Comet back are grounded. The crew agrees "
            "to broadcast his name. Broadcasting flyers is ambiguous. The final heading "
            "appears in two acts, so the source partition still fails.",
            limitations="Permanence and a mountain location exceed the text.",
        )
s.dump(ev / "source-review.json", review)
totals = {"subjects": D(0), "reviews": D(0), "unknown": D(0)}
for wallet in sorted(ev.glob("*-ledger.json")):
    ledger = read(wallet)
    rows = {wallet.stem: ledger} if "settled_usd" in ledger else ledger
    for name, row in rows.items():
        charge = D(row["settled_usd"])
        assert 0 < charge <= D(row["reserved_usd"])
        totals["unknown"] += D(row["unknown_usd"])
        totals["reviews" if name.endswith("-opus") else "subjects"] += charge
totals["combined"] = totals["subjects"] + totals["reviews"]
assert totals["unknown"] == 0 and totals["combined"] == sum(a.o.amount(k) for k in s.CAPS)
s.dump(
    base / "manifest.json",
    dict(
        base="f1a5b5a1752d85ce216221be1d75253876017c41",
        totals_usd={k: str(v) for k, v in totals.items()},
        cap_usd=10,
        reproduction="docs/evals/attempts/069-admitted1214-cineforge.md",
        raw_custody="Ignored owner directory with synthetic inputs and protected receipts.",
        raw=[s.snapshot(p) for p in sorted(out.rglob("*.json"))],
        producers=[
            s.snapshot(p) for p in sorted((s.ROOT / "benchmarks/scripts").glob("*admitted1214.py"))
        ],
        evidence=[s.snapshot(p) for p in sorted(ev.glob("*.json"))],
    ),
)
print(totals)
