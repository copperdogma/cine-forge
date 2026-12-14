"""One cooled-down dispatch for each capacity rejection, preserving 129's wire."""

import sys
import time

import scout129 as owner

s = owner.s
assert owner.arm == "recovery"
lane = sys.argv[1]
assert lane in s.CAPS
first = owner.base / "opening"
assert (
    owner.read(first / (lane + "-transport.json"))["provider_error"]["metadata"]["limit_source"]
    == "upstream_provider_shared_pool"
)
last = max(path.stat().st_mtime for path in owner.out.glob("*/*-raw.json"))
delay = max(0, 75 - (time.time() - last))
time.sleep(delay)
request = lane + "-request.json"
assert (
    owner.read(owner.out / "opening" / request)
    == owner.read(s.OUT / request)
    == s.capture_body(lane)
)
request_post = s.requests.post


def post(*args, **kwargs):
    response = request_post(*args, **kwargs)
    s.dump(
        s.EVIDENCE / (lane + "-recovery.json"),
        {
            "previous_raw_age_seconds": round(time.time() - last, 3),
            "retry_after": response.headers.get("retry-after"),
            "driver": s.snapshot(owner.s.Path(__file__)),
        },
    )
    return response


s.requests.post = post
s.run(lane)
