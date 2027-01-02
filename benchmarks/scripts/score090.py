"""A stress test of acting judgment. Only blind director answers calibrate the judges."""

import re
from collections import Counter
from itertools import product

import perform090 as p
from scenes090 import TIERS

RESULTS = p.e.RESULTS
NAMES = ("astra", "neon")


def words(s):
    return re.findall(
        "[a-z0-9]+", re.sub(r"\b7\b", "seven", s.lower()).replace("’", "'").replace("'", "")
    )


def collect():
    if p.a.read(p.FIX) != p.contract():
        raise ValueError("Fixture drift")
    transcript = p.a.read(RESULTS / "transcripts090.json")
    if transcript["models"] != ["ggml-base.en.bin", "ggml-small.en.bin"]:
        raise ValueError("Unexpected transcribers")
    extra = p.a.read(RESULTS / "adjudication090.json")["clips"]
    cases = []
    ids = set()
    for index in range(3):
        pairs = [p.a.read(RESULTS / f"listen090-{index}-{j}.json") for j in range(2)]
        for row, *answers in zip(p.sources(index), *pairs, strict=True):
            key = row["sha256"]
            judges = {}
            for name, model, answer in zip(NAMES, p.a.prior.MODELS, answers, strict=True):
                uid = answer["response_id"]
                if not uid or uid in ids or answer["model"] != model or answer["clip"] != key:
                    raise ValueError("Bad review assignment")
                ids.add(uid)
                parsed = p.a.Quality.model_validate(
                    {k: answer[k] for k in p.a.Quality.model_fields}
                )
                if not parsed.evidence.strip():
                    raise ValueError("Empty evidence")
                judges[name] = parsed.model_dump()
            texts = transcript["clips"][key]
            if len(texts) != 2:
                raise ValueError("Missing transcript")
            if key in extra:
                texts = [*texts, extra[key]]
            matches = sum(words(t) == words(row["line"]) for t in texts)
            eligible = matches >= 2 and all(
                j[axis] == "accept" for j in judges.values() for axis in ("technical", "words")
            )
            fields = {k: row[k] for k in ("scene", "tier", "line", "context", "direction", "cue")}
            cases.append(
                dict(
                    **fields,
                    id=key,
                    path=row["file"],
                    judges=judges,
                    transcript_matches=matches,
                    eligible=eligible,
                )
            )
    if len({c["id"] for c in cases}) != 27 or len(ids) != 54:
        raise ValueError("Incomplete matrix")
    return cases


def verdicts(row):
    return tuple(row["judges"][k]["plausible"] for k in NAMES)


def rank(rows):
    pairs = [verdicts(r) for r in rows]
    return (
        sum(set(v) == {"accept", "reject"} for v in pairs),
        sum(a != b for a, b in pairs),
        len(set(pairs)),
        min(pairs.count(("accept", "accept")), pairs.count(("reject", "reject"))),
    )


def select(cases):
    pools = [[r for r in cases if r["scene"] == i and r["eligible"]] for i in range(9)]
    options = (
        group
        for group in product(*pools)
        if Counter(r["tier"] for r in group) == dict.fromkeys(TIERS, 3)
    )
    selected = max(options, key=rank, default=None)
    if selected is None:
        raise ValueError("Cannot cover nine distinct scenes with three clean takes per tier")
    return list(selected)


def summarize(rows):
    result = dict(
        n=len(rows),
        eligible=sum(r["eligible"] for r in rows),
        disagreements=sum(a != b for a, b in map(verdicts, rows)),
    )
    for name in NAMES:
        result[name] = {
            k: dict(Counter(r["judges"][name][k] for r in rows))
            for k in ("words", "technical", "plausible")
        }
    return result


def main():
    cases = collect()
    panel = select(cases)
    stats = {k: summarize([r for r in cases if r["tier"] == k]) for k in TIERS}
    stats.update(all=summarize(cases), panel=summarize(panel))
    p.e.old.freeze(RESULTS / "score090.json", dict(cases=cases, summary=stats))
    p.e.old.freeze(RESULTS / "listen090.json", panel)
    print(stats)


if __name__ == "__main__":
    main()
