"""Report ordinary scene fit and counter-direction responses with separate denominators."""

import argparse
from collections import Counter

from listen085 import cohort, e, listener, score


def verify(data):
    score.verify_panel(data)
    if listener.assemble(data["calls"]) != data["cases"]:
        raise ValueError("Changed vote assignment")
    for i, (model, voice) in enumerate(e.ROSTER):
        for key in e.KEYS:
            r = data["recordings"][e.old.stem(i, key)]
            req = r["request"]
            text, (first, last, brief) = e.script(i, key)
            if model == e.cast.GOOGLE:
                content = req["input"][0]["content"][0]
                if (content["text"], content["annotations"][0]["style"]) != (text, brief or first):
                    raise ValueError("Wrong natural-language brief")
            else:
                if last:
                    a, b = text.rsplit(". ", 1)
                    text = f"{a}. [{last}] {b}"
                if (req["input"], req["voice"]) != (f"[{first}] {text}", voice):
                    raise ValueError("Wrong inline cue")


def summarize(data):
    verify(data)
    result = score.summarize(data)
    for model in result["groups"]["direction"]:
        rows = [
            r for r in data["cases"] if r["kind"] == "direction" and e.ROSTER[r["i"]][0] == model
        ]
        intended = [r for r in rows if not e.alternative(r["i"], r["key"])]
        probes = [r for r in rows if e.alternative(r["i"], r["key"])]
        if len(intended) != 6 or len(probes) != 6:
            raise ValueError("Unbalanced scenes")
        q = score.counts(intended, data["recordings"])
        pairs = Counter()
        for row in probes:
            pairs["/".join(v["decision"] for v in row["reviews"])] += 1
        q["challenges"] = dict(
            n=len(probes),
            votes=pairs,
            judges={
                m: dict(Counter(r["reviews"][j]["decision"] for r in probes))
                for j, m in enumerate(score.JUDGES)
            },
        )
        total = score.counts(rows, data["recordings"])
        for field in ("cost_usd", "latency_ms", "syntheses"):
            q[field] = total[field]
        result["groups"]["direction"][model] = q
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--task", choices=tuple(score.KINDS))
    args = cli.parse_args()
    with cohort():
        summary = summarize(e.panel.read(e.REPORT))
        e.old.freeze(e.REPORT.with_name("perform085-scores.json"), summary)
        print(summary["groups"][args.task] if args.task else summary)
