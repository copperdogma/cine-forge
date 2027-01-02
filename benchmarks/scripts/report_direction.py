"""Score 075 without revealing individual choices or sending director feedback."""

import argparse
import json
from collections import Counter
from statistics import mean

from audio_listener import Verdict, digest
from audition_session import current
from build_direction_room import HOME
from direction_takes import PANEL, RESULT
from director_listening import MODELS, PROMPTS
from report_director_listening import stats

SIZES = {"acting": 8, "identity": 8, "intensity": 4, "timing": 4}


def verify(panel, report):
    if panel["prompt"] != PROMPTS["revised"] or panel["models"] != list(MODELS):
        raise ValueError("Unexpected judge contract")
    cases = {c["id"]: c for c in panel["cases"]}
    if len(cases) != 24 or Counter(c["axis"] for c in panel["cases"]) != SIZES:
        raise ValueError("Incomplete panel")
    for c in cases.values():
        if c["expected"] not in ([None] if c["axis"] == "acting" else ["accept", "reject"]):
            raise ValueError("Invalid key")
    seen = set()
    groups = {m: {} for m in MODELS}
    for r in report["results"]:
        m, k, rid = r["model"], r["id"], r["response_id"]
        if (
            m not in groups
            or k not in cases
            or k in groups[m]
            or not rid
            or rid in seen
            or r["axis"] != cases[k]["axis"]
            or r["decision"] not in ("accept", "reject", "unsure")
        ):
            raise ValueError("Invalid or duplicate receipt")
        Verdict(decision=r["decision"], evidence=r["evidence"])
        seen.add(rid)
        groups[m][k] = r
    if any(g.keys() != cases.keys() for g in groups.values()):
        raise ValueError("Incomplete comparison")
    return cases, groups


def director_key(session, cases):
    final, quality = {}, {}
    if session:
        for k, t in session.ratings.items():
            if k not in cases:
                raise ValueError("Unknown rating")
            a = t.correction or t
            if a.blind_call and a.decision:
                final[k] = "accept" if a.blind_call == "keep" else "reject"
                if a.decision != "unsure":
                    quality[k] = "accept" if a.decision == "usable" else "reject"
    return final, quality


def summarize(cases, groups, session=None):
    final, quality = director_key(session, cases)
    result = []
    for m, rows in groups.items():
        scores = {}
        for axis in SIZES:
            part = {k: r for k, r in rows.items() if r["axis"] == axis}
            truth = {k: cases[k]["expected"] for k in part if cases[k]["expected"]}
            scores[axis] = dict(
                reference=stats(part, truth) if truth else None,
                calls=dict(Counter(v["decision"] for v in part.values())),
                director_call=stats(part, final) if final else None,
                director_quality=stats(part, quality) if quality else None,
            )
        result.append(
            dict(
                model=m,
                scores=scores,
                seconds=mean(r["seconds"] for r in rows.values()),
                cost=mean(r["cost"] for r in rows.values()),
            )
        )
    return result


def score(director=False):
    panel = json.loads(PANEL.read_text())
    report = json.loads(RESULT.read_text())
    if report["panel"] != digest(PANEL.read_bytes()):
        raise ValueError("Panel mismatch")
    cases, groups = verify(panel, report)
    session = None
    if director:
        key = json.loads((HOME / "key.json").read_text())
        items = json.loads((HOME / "cases.json").read_text())
        if key["panel"] != digest(json.dumps(items, sort_keys=True).encode()):
            raise ValueError("Wrong room")
        if {r["id"]: r["audio"] for r in items} != {k: c["hashes"] for k, c in cases.items()}:
            raise ValueError("Wrong recordings")
        session = current(HOME, key)
    return summarize(cases, groups, session)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--director", action="store_true")
    print(json.dumps(score(cli.parse_args().director), indent=2))
