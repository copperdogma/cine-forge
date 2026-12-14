"""Attempt 068. Continue the synthetic 1214 screens with only DeepSeek upstream."""

import fcntl
import sys

import scout129 as owner

s = owner.s
review = owner.review
D = owner.D
s.PROVIDER_NAME = "DeepSeek"
s.PROVIDER_TAG = "deepseek"
s.PRICES = dict(prompt=0.30, completion=1.20)
owner.base = s.ROOT / "docs/evals/evidence/scout-129-upstream1214"
owner.out = s.ROOT / "output/evals/scout-129-upstream1214"
owner.out.mkdir(exist_ok=True, parents=True)
lock = (owner.out / "dispatch.lock").open("a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
s.OUT = review.OUT = owner.out / owner.arm
s.EVIDENCE = review.EVIDENCE = owner.base / owner.arm
s.FROZEN = {k: (*v, "benchmarks/scripts/upstream1214.py") for k, v in s.FROZEN.items()}


def body(payload):
    wire = owner.body(payload)
    wire["provider"].update(data_collection="allow", zdr=False)
    assert wire["provider"]["only"] == ["deepseek"]
    assert not wire["provider"]["allow_fallbacks"]
    return wire


def check_route():
    path = "/models/" + s.MODEL + "/endpoints"
    public = s.get(path)["endpoints"]
    authorized = s.get(path, authenticated=True)["endpoints"]
    (endpoint,) = [row for row in public if row["tag"] == "deepseek"]
    assert endpoint["name"] == "DeepSeek | " + s.CANONICAL_ALIAS
    assert {"reasoning", "structured_outputs", "response_format"} <= set(
        endpoint["supported_parameters"]
    )
    assert endpoint["context_length"] <= s.CONTEXT
    for row in [endpoint["pricing"], *endpoint["pricing"].get("overrides", [])]:
        for key, limit in s.PRICES.items():
            assert D(row[key]) * 1000000 <= D(str(limit))
    r = s.requests.get(s.ROUTER + "/key", headers=s.auth(), timeout=30)
    r.raise_for_status()
    s.dump(
        s.EVIDENCE / "route.json",
        dict(
            public=endpoint,
            authenticated_providers=[x["tag"] for x in authorized],
            key_http=r.status_code,
        ),
    )


def reserve(lane, payload):
    assert payload["max_tokens"] == 16384
    worst = (D("0.30") * s.CONTEXT + D("1.20") * 16384) * D("1.10") / 1000000
    assert owner.amount(lane) + worst <= s.CAPS[lane]
    return worst


s.route_body = body
s.check_route = check_route
s.reservation = owner.reserve = reserve


if __name__ == "__main__":
    assert __debug__
    cmd = sys.argv[1]
    if cmd == "preflight":
        assert not (s.EVIDENCE / "matrix.json").exists()
        owner.preflight()
        p = s.EVIDENCE / "matrix.json"
        matrix = owner.read(p)
        matrix.update(provider=s.PROVIDER_NAME)
        s.dump(p, matrix)
    elif cmd in s.CAPS:
        assert owner.arm in ("opening", "recovery") or owner.arm.startswith(cmd + "-")
        assert owner.read(s.EVIDENCE / "matrix.json")["provider"] == s.PROVIDER_NAME
        s.run(cmd)
