"""Scout 129. Use the owner adapters and the Attempt 064 paired review."""

import fcntl
import sys
from decimal import Decimal as D

import review_glm54_cineforge_screen as review

s = review.screen
s.MODEL = "deepseek/deepseek-v4.1-flash-1214"
s.CANONICAL_ALIAS = "deepseek/deepseek-v4.1-flash-20261214"
s.PROVIDER_NAME = "Cloudflare"
s.PROVIDER_TAG = "cloudflare"
s.PRICES = dict(prompt=0.15, completion=0.60)
s.CAPS = dict(frames=D("8.5"), script=D("1.5"))
base = s.ROOT / "docs/evals/evidence/scout-129-deepseek1214"
out = s.ROOT / "output/evals/scout-129-deepseek1214"
out.mkdir(exist_ok=True, parents=True)
lock = (out / "dispatch.lock").open("a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
arm = sys.argv[2] if len(sys.argv) > 2 else "opening"
assert arm in ["opening", "script-high", "frames-low", "recovery"]
s.OUT = review.OUT = out / arm
s.EVIDENCE = review.EVIDENCE = base / arm
s.FROZEN = {
    k: (
        *v,
        "benchmarks/scripts/scout129.py",
        "benchmarks/scripts/review_glm54_cineforge_screen.py",
        "benchmarks/providers/video_understanding_provider.py",
        "benchmarks/providers/script_bible_runtime_provider.py",
    )
    for k, v in s.FROZEN.items()
}
read = review.read
old_route = s.route_body


def body(payload):
    b = old_route(payload)
    b["max_tokens"] = 16384
    if arm in ["script-high", "frames-low"]:
        b["reasoning"]["effort"] = arm.split("-")[1]
    assert b["response_format"]["json_schema"]["strict"] is True
    return b


s.route_body = body


def check_route():
    rows = s.get("/models/" + s.MODEL + "/endpoints", authenticated=True)["endpoints"]
    (endpoint,) = [e for e in rows if e["tag"] == "cloudflare"]
    assert endpoint["name"] == "Cloudflare | " + s.CANONICAL_ALIAS
    assert {"reasoning", "structured_outputs", "response_format"} <= set(
        endpoint["supported_parameters"]
    )
    assert endpoint["context_length"] <= s.CONTEXT
    for key, limit in s.PRICES.items():
        assert D(endpoint["pricing"][key]) * 1000000 <= D(str(limit))
    assert any(
        e["name"] == endpoint["name"] and e["safety_retention"] is False
        for e in s.get("/endpoints/zdr")
    )
    r = s.requests.get(s.ROUTER + "/key", headers=s.auth(), timeout=30)
    r.raise_for_status()
    s.dump(s.EVIDENCE / "route.json", dict(endpoint=endpoint, zdr=True, key_http=r.status_code))


s.check_route = check_route


def amount(lane):
    total = D(0)
    for p in base.glob("*/" + lane + "*-ledger.json"):
        rows = read(p)
        for row in [rows] if "settled_usd" in rows else rows.values():
            total += D(row["settled_usd"]) + D(row["unknown_usd"])
    return total


def reserve(lane, payload):
    assert payload["max_tokens"] == 16384
    worst = (D("0.15") * s.CONTEXT + D("0.60") * 16384) * D("1.10") / 1000000
    assert amount(lane) + worst <= s.CAPS[lane]
    return worst


s.reservation = reserve
physical = review.physical


def guarded(lane, name, wire, headers):
    directory = s.EVIDENCE / (lane + "-review-ledger.json")
    if not directory.exists() or name not in read(directory):
        assert amount(lane) + review.RESERVES.get(name, review.RESERVES["opus"]) <= s.CAPS[lane]
    return physical(lane, name, wire, headers)


review.physical = guarded


def preflight():
    s.preflight()
    _, _, _, cases = review.previous.configured()
    opening = next(c for c in cases if c["vars"]["evaluation_id"] == "vfp_active_001")
    controls = {}
    for label in ("sol", "luna"):
        wire = review.previous.render(label, opening)
        review.previous.verify_openai_wire(
            label, wire["payload"], review.previous.request_for(label, opening)
        )
        path = s.OUT / (label + "-freeze.json")
        s.dump(path, wire)
        controls[label] = dict(
            request=s.snapshot(path),
            model=wire["payload"]["model"],
            max_output=wire["payload"]["max_output_tokens"],
        )
    plan = dict(
        groups="one independent request per subject, concurrency one, no subject cache",
        opening=["vfp_active_001", "Open Frequency"],
        controls=controls,
        judge=review.MODEL,
        max_judge_usd=str(review.RESERVES["opus"]),
        max_subject_usd=str(reserve("frames", read(s.OUT / "frames-request.json")["body"])),
        reserves={k: str(v) for k, v in s.CAPS.items()},
        provider="Cloudflare",
    )
    s.dump(s.EVIDENCE / "matrix.json", plan)
    print(plan)


if __name__ == "__main__":
    assert __debug__
    cmd = sys.argv[1]
    if cmd == "preflight":
        preflight()
    elif cmd in s.CAPS:
        assert arm in ("opening", "recovery") or arm.startswith(cmd + "-")
        assert read(s.EVIDENCE / "matrix.json")["provider"] == "Cloudflare"
        s.run(cmd)
