"""Offline verify late metadata, replay exact owner wire and settle without POST."""

import sys
from decimal import Decimal

import admitted1214 as a

s = a.s
read = a.o.read
assert __debug__
lane = sys.argv[1]
assert lane in s.CAPS
raw = read(s.OUT / f"{lane}-raw.json")
g = read(s.OUT / f"{lane}-late-get.json")
first = read(s.EVIDENCE / f"{lane}-transport.json")
assert raw["id"] == g["id"] == first["request_id"]
assert s.qualifies_identity(raw, g)
assert g["provider_responses"][0]["model_permaslug"] == s.CANONICAL_ALIAS
assert raw["usage"]["cost"] == g["total_cost"]
wire = read(s.OUT / f"{lane}-request.json")


def replay(url, body):
    assert wire == dict(url=url, body=s.route_body(body))
    return raw


result = s.invoke(lane, replay)
assert not result.get("error"), result.get("error")
ledger = s.EVIDENCE / f"{lane}-ledger.json"
row = read(ledger)
cost = Decimal(str(g["total_cost"]))
assert 0 <= cost <= Decimal(row["reserved_usd"])
row.update(state="settled", settled_usd=str(cost), unknown_usd="0")
s.dump(ledger, row)
s.dump(s.OUT / f"{lane}-adapter-result.json", result)
if first.get("generation") is None:
    s.dump(s.EVIDENCE / f"{lane}-transport-first.json", first)
    first.update(
        generation=g,
        adapter_replayed=True,
        exact_dated_identity_proven=True,
        late_generation_get=True,
    )
    s.dump(s.EVIDENCE / f"{lane}-transport.json", first)
